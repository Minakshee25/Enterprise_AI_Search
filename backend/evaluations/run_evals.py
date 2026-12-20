"""Local graph-level baseline evaluation; execute from the backend directory.

This runner deliberately does not invoke the authenticated HTTP API, change the
index, or make live web calls. Answer correctness is reviewed separately.
"""
import argparse
import asyncio
import csv
import json
import os
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / 'datasets' / 'foundation_v1.jsonl'


def load_cases(path=DATASET):
    cases = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if len({c['id'] for c in cases}) != len(cases):
        raise ValueError('Duplicate case IDs')
    return cases


def includes_groups(text, groups):
    """Heuristic only: one alternative from each group must appear."""
    text = (text or '').casefold()
    return all(any(term.casefold() in text for term in group) for group in groups)


def evidence_hit(chunks, evidence, policy_filename):
    retrieved = {(Path(str(c.get('filename', '')).replace('\\','/')).name.casefold(), c.get('page_number')) for c in chunks[:5]}
    expected = {(Path(policy_filename or e['filename']).name.casefold(), e['page_number']) for e in evidence}
    return bool(retrieved & expected)


def assess(case, state, nodes, error, policy_filename):
    checks = {'execution': error is None,
              'route': state.get('route') == case['expected_route'],
              'language': state.get('language') == case['expected_language']}
    if case['stage'] == 'full':
        checks['response_completed'] = any(n in nodes for n in ('final_response','simple_response')) and bool(str(state.get('final_answer') or '').strip())
        if case.get('evidence'):
            checks['evidence_hit_at_5'] = evidence_hit(state.get('retrieved_chunks') or [],case['evidence'],policy_filename)
        if case.get('context_terms'):
            checks['context_keyword_proxy'] = includes_groups(state.get('contextual_query'), case['context_terms'])
        if case.get('translation_terms'):
            checks['translation_keyword_proxy'] = includes_groups(state.get('normalized_query'),case['translation_terms'])
    return checks


async def execute_case(case, graph, human_cls, ai_cls, args):
    history = [human_cls(content=m['content']) if m['role']=='user' else ai_cls(content=m['content']) for m in case.get('history', [])]
    config = {'configurable': {'thread_id': f'eval-{uuid4()}'},
              'tags': ['foundation-eval',case['category']],
              'metadata': {'eval_case_id':case['id']}}
    state, nodes = {}, []
    error = None
    start = time.perf_counter()

    async def consume():
        kwargs = {'stream_mode':'updates','interrupt_before':['web_agent']}
        if case['stage'] == 'routing':
            kwargs['interrupt_after'] = ['supervisor','simple_response']
        async for updates in graph.astream({'messages': history+[human_cls(content=case['query'])]},config=config,**kwargs):
            for node, update in updates.items():
                if node.startswith('__'):
                    continue
                nodes.append(node)
                if isinstance(update,dict):
                    state.update({k:v for k,v in update.items() if k!='messages'})

    try:
        await asyncio.wait_for(consume(), timeout=args.timeout)
    except Exception as exc:
        # Avoid persisting exception messages which could contain secrets.
        error = type(exc).__name__
        # Node outputs emitted before the failure remain available in the report.
    elapsed = round(time.perf_counter()-start,3)
    checks = assess(case,state,nodes,error,args.policy_filename)
    answer = state.get('final_answer') or ''
    review_required = bool(case.get('reference_answer')) and bool(answer)
    return {'id':case['id'],'category':case['category'],'stage':case['stage'],
            'query':case['query'],'expected_route':case['expected_route'],'actual_route':state.get('route'),
            'expected_language':case['expected_language'],'actual_language':state.get('language'),
            'normalized_query':state.get('normalized_query'),'contextual_query':state.get('contextual_query'),
            'executed_nodes':nodes,'latency_seconds':elapsed,'error_type':error,'checks':checks,
            'automated_pass':all(checks.values()),'answer_review':'pending' if review_required else ('unavailable' if case.get('reference_answer') else 'not_applicable'),
            'reference_answer':case.get('reference_answer'),'answer':answer,
            'retrieved_sources':[{'filename':c.get('filename'),'page_number':c.get('page_number'),'chunk_index':c.get('chunk_index'),'score':c.get('score')} for c in (state.get('retrieved_chunks') or [])[:5]]}


async def run(cases,args):
    # Set before importing the application / LangSmith. Tracing is opt-in for synthetic data only.
    os.environ['LANGSMITH_TRACING'] = 'true' if args.trace else 'false'
    os.environ['LANGCHAIN_TRACING_V2'] = 'true' if args.trace else 'false'
    if args.trace:
        os.environ.setdefault('LANGSMITH_PROJECT','enterprise-ai-search-evals')
    from langchain_core.messages import HumanMessage, AIMessage
    from app.cache.redis import connect_redis, close_redis
    from app.graph.chat_graph import chatbot
    from app.config import settings
    # Redis is required by the existing knowledge path. Route-only cases do not need Redis.
    needs_redis = any(c['stage']=='full' for c in cases)
    try:
        if needs_redis:
            await connect_redis()
        results = []
        for i,case in enumerate(cases,1):
            result = await execute_case(case,chatbot,HumanMessage,AIMessage,args)
            results.append(result)
            failed = [k for k,v in result['checks'].items() if not v]
            status = 'FAIL' if failed else ('REVIEW' if result['answer_review']=='pending' else 'PASS')
            print(f"[{i}/{len(cases)}] {case['id']} {status} ({result['latency_seconds']}s)" + (': '+', '.join(failed) if failed else '') + (f" [{result['error_type']}]" if result['error_type'] else ''),flush=True)
        return results, {'provider':settings.llm_provider,'model':settings.llm_model,'embedding_model':settings.embedding_model}
    finally:
        if needs_redis:
            await close_redis()


def save_report(results,model,args):
    ts = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S_%fZ')
    folder = ROOT/'results'/f'{ts}_{args.label}'
    folder.mkdir(parents=True,exist_ok=False)
    counts = defaultdict(lambda:[0,0])
    for r in results:
        for k,v in r['checks'].items():
            counts[k][0] += int(v)
            counts[k][1] += 1
    summary = {'model':model,'label':args.label,'dataset':str(args.dataset.name),'case_count':len(results),
               'automated_pass_count':sum(r['automated_pass'] for r in results),
               'checks':{k:{'passed':a,'total':b,'rate':round(a/b,4)} for k,(a,b) in counts.items()},
               'answer_review_pending':sum(r['answer_review']=='pending' for r in results),
               'limitations':['Evidence hit@5 is page-level, not chunk-level recall.','Keyword proxies do not measure semantic correctness.','Seeded history isolates follow-up understanding; it is not a persistence test.','Live web tools are blocked; web routing only is tested.','Cache state is not controlled; latency is diagnostic, not an SLA benchmark.']}
    (folder/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    (folder/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    with (folder/'answer_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['id','category','query','reference_answer','answer','answer_review','correctness_0_or_1','faithfulness_0_or_1','review_notes']
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');writer.writeheader()
        for r in results:
            if r['reference_answer']:
                writer.writerow(r)
    print('\nAUTOMATED CHECKS (not answer accuracy)')
    for name,(a,b) in counts.items():
        print(f'{name:28} {a:3}/{b:<3} {a/b:6.1%}')
    print(f"All automated checks passed: {summary['automated_pass_count']}/{len(results)}")
    print(f"Answers awaiting review: {summary['answer_review_pending']}")
    print(f'Reports: {folder}')
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',type=Path,default=DATASET)
    parser.add_argument('--category',choices=['simple','routing','knowledge','unanswerable','multi_turn','multilingual'])
    parser.add_argument('--case',action='append',help='Select one or more case IDs, e.g. --case S03 --case K01')
    parser.add_argument('--limit',type=int)
    parser.add_argument('--list',action='store_true',help='List selected cases without starting services')
    parser.add_argument('--label',default='baseline',help='Report label, e.g. after_router_fix')
    parser.add_argument('--policy-filename',help='Override expected filename ONLY after confirming the indexed PDF has identical content.')
    parser.add_argument('--timeout',type=float,default=180)
    parser.add_argument('--trace',action='store_true',help='Opt in to LangSmith tracing for synthetic data only; set LANGSMITH_API_KEY in environment.')
    args=parser.parse_args()
    if not args.label.replace('_','').replace('-','').isalnum():
        parser.error('Label must contain only letters, digits, underscores or hyphens.')
    if args.limit is not None and args.limit<1 or args.timeout<=0:
        parser.error('Limit and timeout must be positive.')
    cases=load_cases(args.dataset)
    if args.category: cases=[c for c in cases if c['category']==args.category]
    if args.case: cases=[c for c in cases if c['id'] in args.case]
    if args.limit: cases=cases[:args.limit]
    if not cases: parser.error('No matching cases.')
    if args.list:
        print(dict(Counter(c['category'] for c in cases)))
        for c in cases: print(f"{c['id']} [{c['category']}] {c['query']}")
        return 0
    # app.config loads backend/.env later (inside run), so also accept a key set there.
    from dotenv import dotenv_values
    if args.trace and not (os.getenv('LANGSMITH_API_KEY') or dotenv_values('.env').get('LANGSMITH_API_KEY')):
        parser.error('--trace requires LANGSMITH_API_KEY in the environment or backend/.env.')
    print(f'Running {len(cases)} cases. LangSmith tracing: {args.trace}. Live web calls: disabled.',flush=True)
    results,model=asyncio.run(run(cases,args))
    summary=save_report(results,model,args)
    return int(summary['automated_pass_count']!=len(results))


if __name__=='__main__':
    raise SystemExit(main())
