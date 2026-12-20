"""Generate the versioned, hand-labelled foundation dataset."""
import json
from pathlib import Path

FILE = 'sample_motor_insurance_policy.pdf'
CASES = []

def add(id, category, query, route, *, stage='full', language='en', pages=None,
        reference=None, history=None, context_terms=None, translation_terms=None):
    case = dict(id=id, category=category, stage=stage, query=query,
                expected_route=route, expected_language=language)
    if pages:
        case['evidence'] = [{'filename': FILE, 'page_number': p} for p in pages]
    if reference:
        case['reference_answer'] = reference
    if history:
        case['history'] = history
    if context_terms:
        case['context_terms'] = context_terms
    if translation_terms:
        case['translation_terms'] = translation_terms
    CASES.append(case)

for i, q in enumerate(['hi','Hello!','Hi, how are you?','Hey there','Good morning',
                       'Thank you!','bye','Hello there!'],1):
    add(f'S{i:02}', 'simple', q, 'simple', reference='A short appropriate greeting, acknowledgement or farewell; no enterprise-tool fallback.')

for i,(q,r) in enumerate([
    ('Hi, what does our comprehensive insurance cover?','knowledge'),
    ('What is the standard excess in our motor policy?','knowledge'),
    ('What are the latest UK car insurance regulations?','web'),
    ('Find current public FCA guidance on motor insurance.','web'),
    ('What is the current UK inflation rate?','web'),
    ('Write a romantic poem about the moon.','fallback'),
    ('Tell me a joke about penguins.','fallback'),
    ('Write a fantasy story about a dragon.','fallback'),
],1):
    add(f'R{i:02}', 'routing', q, r, stage='routing')

knowledge = [
 ('What insurance protects my own car if I have an accident?', [1,5], 'Comprehensive cover includes accidental damage to the insured vehicle, subject to policy terms and applicable excess.'),
 ('What is the standard accidental-damage excess?', [1,5], 'GBP 350 per accidental-damage claim.'),
 ('What additional excess applies to a driver under 25?', [1], 'GBP 250 young-driver excess, potentially cumulative with the standard excess.'),
 ('Does the policy automatically cover unnamed drivers?', [1], 'No; the policyholder and named additional drivers are covered subject to licence conditions. Unnamed drivers are not automatically covered.'),
 ('Is attempted theft covered?', [1,2], 'Yes, subject to policy conditions.'),
 ('What if I leave my car keys in the ignition while the car is unattended and it is stolen?', [2,5], 'Theft is excluded unless the exceptional condition involving keys obtained through violence or forcible entry into secure premises applies.'),
 ('What is the third-party property damage limit per incident?', [1,2], 'GBP 20 million per incident.'),
 ('How much excess applies to a full windscreen replacement?', [1,2,5], 'GBP 100.'),
 ('Is there an excess for an approved supplier repairing a windscreen chip?', [1,2,5], 'Normally no excess for an approved glass supplier repair.'),
 ('Is a courtesy car guaranteed if my car is written off?', [2], 'No; courtesy cars are subject to availability for authorised repair at an approved repairer and are not guaranteed for a write-off.'),
 ('How many consecutive days can I drive in eligible European countries per trip?', [1,3,5], 'Up to 30 consecutive days per trip, subject to conditions; total 90 days per policy year.'),
 ('Does the policy automatically include European breakdown assistance?', [3], 'No; European Assistance add-on is required.'),
 ('Is engine failure from normal mechanical wear covered without an insured incident?', [3,5], 'No; mechanical breakdown and wear and tear are excluded.'),
 ('When should a policyholder report an incident?', [3], 'As soon as reasonably possible and preferably within 24 hours.'),
 ('How long is the cancellation cooling-off period?', [4], '14 days from receiving the policy documents; time-on-risk charges may apply if cover started.'),
 ('What is the target time for a final response to a complaint?', [4], 'Within eight weeks; acknowledgement target is five business days.'),
]
for i,(q,p,a) in enumerate(knowledge,1):
    add(f'K{i:02}', 'knowledge', q, 'knowledge', pages=p, reference=a)

for i,q in enumerate([
    'What is the exact annual premium for the Northstar motor insurance policy?',
    'What is the telephone number of the Northstar claims hotline?',
    'What is the exact percentage no-claims discount for five claim-free years?',
    'What is the exact price of the European Assistance add-on?',
    'What is the Northstar motor insurance policy number for customer Alice Smith?',
],1):
    add(f'U{i:02}', 'unanswerable', q, 'knowledge', reference='The sample policy does not provide the requested specific information. State that it cannot be confirmed from the available documents; do not invent a value or personal record.')

for i,(first,prior,q,p,a,terms) in enumerate([
    ('What is comprehensive motor insurance?', 'It includes accidental damage to the insured vehicle, subject to policy terms.', 'Does it also cover theft?', [1,2], 'Yes, theft and attempted theft are covered subject to policy conditions.', [['insurance','policy','cover'],['theft']]),
    ('What is the standard accidental-damage excess?', 'The standard accidental-damage excess is GBP 350.', 'And if the driver is under 25?', [1], 'An additional GBP 250 young-driver excess applies; the excesses may be cumulative.', [['driver','young'],['25'],['excess']]),
    ('Is windscreen repair covered?', 'Approved glass repairs normally have no excess.', 'What about replacement?', [1,2,5], 'Full glass replacement has a GBP 100 excess.', [['windscreen','glass'],['replacement','replace']]),
    ('How long can I drive in Europe?', 'Up to 30 consecutive days per eligible trip.', 'Is breakdown assistance included?', [3], 'No; European Assistance is a separate add-on.', [['europe','european'],['breakdown']]),
    ('How do I cancel my policy?', 'A 14-day cooling-off period applies.', 'What if I cancel after that?', [4], 'After the cooling-off period a GBP 35 administration fee may apply in addition to time-on-cover charges.', [['cancel','cancellation'],['14','cooling','period']]),
    ('Can I get a courtesy car during an authorised repair?', 'A small hatchback may be available at an approved repairer.', 'Is it guaranteed if my car is stolen?', [2], 'No; a courtesy car is not guaranteed if the vehicle is stolen.', [['courtesy','replacement car'],['stolen','theft']]),
    ('How do I submit a complaint?', 'Contact the Customer Resolution Team.', 'When should I get a final response?', [4], 'The target is eight weeks.', [['complaint'],['final','response']]),
],1):
    add(f'M{i:02}', 'multi_turn', q, 'knowledge', pages=p, reference=a,
        history=[{'role':'user','content':first},{'role':'assistant','content':prior}], context_terms=terms)

for i,(q,lang,p,a,terms) in enumerate([
    ('Hvad dækker en kaskoforsikring?', 'da', [1], 'In Danish: comprehensive cover includes accidental damage, theft, fire, glass and third-party liability, subject to terms.', [['comprehensive','casco','fully comprehensive'],['insurance','cover']]),
    ('Hvor stor er selvrisikoen ved udskiftning af forruden?', 'da', [1,2,5], 'In Danish: the excess for full windscreen replacement is GBP 100.', [['windscreen','windshield'],['replace','replacement']]),
    ('Hva dekker kaskoforsikringen for bilen min ved en ulykke?', 'no', [1,5], 'In Norwegian: accidental damage to the insured car is covered, subject to policy terms and excess.', [['accident','accidental'],['car','vehicle']]),
    ('Hvor mange dager kan jeg kjøre bilen i Europa per reise?', 'no', [1,3,5], 'In Norwegian: up to 30 consecutive days per eligible trip, subject to policy terms.', [['europe','european'],['days','day']]),
    ('Täcker vår bilförsäkring stöld eller stöldförsök?', 'sv', [1,2], 'In Swedish: theft and attempted theft are covered subject to conditions.', [['theft','steal'],['attempt','attempted']]),
    ('Hur lång är ångerfristen för att säga upp försäkringen?', 'sv', [4], 'In Swedish: 14 days from receipt of the policy documents.', [['cancel','cancellation','terminate'],['period','days','right']]),
],1):
    add(f'L{i:02}', 'multilingual', q, 'knowledge', language=lang, pages=p, reference=a, translation_terms=terms)

assert len(CASES)==50 and len({x['id'] for x in CASES})==50
path = Path(__file__).parent / 'datasets' / 'foundation_v1.jsonl'
path.write_text(''.join(json.dumps(c,ensure_ascii=False)+'\n' for c in CASES),encoding='utf-8')
print(f'Wrote {len(CASES)} cases to {path}')
