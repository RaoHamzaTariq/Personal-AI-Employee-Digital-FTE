# Domain Classification Indicators

Use these keywords and patterns to determine if an incoming item belongs to the **Business** or **Personal** domain.

## Business Indicators
- **Financial**: invoice, payment, revenue, expense, budget, cost, price, pricing, profit, quarterly, annual, report.
- **Operations**: project, task, deadline, schedule, meeting, agenda, work, office, corporate, executive, manager, employee.
- **External**: client, vendor, customer, stakeholder, presentation, lead, prospect, networking, connect.
- **Email Domains**: `@company.com`, `@business.com`, `@corp.com`, `@inc.com`.

## Personal Indicators
- **Family**: family, spouse, kids, kid, child, children, mother, father, parent, sibling, friend, acquaintance.
- **Home/Health**: house, apartment, insurance, doctor, medical, appointment, private, health, clinic, hospital.
- **Leisure**: vacation, holiday, personal_finances, birthday, party, event.

## Rules of Thumb
1. **High Confidence (>0.8)**: If an item contains 3+ unique indicators of one domain and 0 of the other.
2. **Ambiguity**: If indicators are mixed or missing, route to **General** for manual classification.
3. **Threading**: In emails, check the `subject` and `sender` heavily as they carry higher weights.
