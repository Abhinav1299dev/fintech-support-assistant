# DemoFin FAQ

> DemoFin is a fictional business-payments platform used as sample data for this project.

## About the platform

**What is DemoFin?** DemoFin is a business payments platform. It provides accounts, payments and compliance checks through an API and a web dashboard. Regulated banking services are provided by licensed partner banks.

**Does DemoFin hold my money?** No. Customer funds are held by licensed partner banks in safeguarded accounts. DemoFin runs the software.

**Who is the platform for?** Registered businesses such as online merchants, software companies and payment providers.

**Can an individual open an account?** No. Accounts are available to registered businesses only.

## Products

**What products are available?** Business accounts, outgoing and incoming payments, payment links for merchants, corporate cards, and compliance screening.

**What is an IBAN?** An International Bank Account Number, the standard account identifier used across Europe and many other regions. Each business account comes with its own IBAN.

**How many currencies are supported?** Accounts can hold and send the major currencies, including EUR, GBP and USD.

**Do you offer cards?** Yes. Corporate debit cards linked to the business account, with spending limits and instant freeze from the dashboard.

## Payments

**Which payment networks do you support?** SEPA, SWIFT and local transfers in supported countries.

**How fast are payments?** SEPA Instant payments usually arrive within seconds. SWIFT payments usually arrive within one to two business days.

**Is there a maximum transfer size?** There is no fixed limit, but transfers above $50,000 are reviewed by a person before they are released.

**Can I track an international payment?** Yes. The dashboard shows the status of each payment until it is delivered.

## Onboarding

**How long does onboarding take?** Most applications are reviewed within a few business days. Accounts are usually ready within two weeks, depending on how quickly documents are provided.

**What is KYC?** Know Your Customer: the identity and business checks a regulated provider must complete before a customer can move money.

**What documents do I need?** Proof of company registration, proof of business address, and identification for directors and owners. More documents may be requested in some cases.

**What happens if my application is rejected?** You receive the reason by email and may apply again once the issue is resolved.

## API and developers

**What does the API look like?** A REST API with JSON requests and signed webhooks.

**Which languages have SDKs?** Python, TypeScript and Java.

**Is there a sandbox?** Yes. A sandbox with test data is available, so you can build and test before going live.

**How do I authenticate?** With API keys from the dashboard. Never share a key or commit it to source control. Keys can be rotated at any time.

**What is a webhook?** An automatic message the platform sends to a URL you choose when something happens, such as a payment arriving, so you don't have to keep checking.

## Compliance

**What screening runs on transactions?** Payments are screened against sanctions lists before they are released, and accounts are monitored for unusual activity.

**What is AML?** Anti-Money Laundering: the controls that detect and stop money from illegal activity moving through the system.

**Why was my transaction held?** A payment may be held when screening finds a possible match, when the amount is above a review threshold, or when the activity is unusual for the account. Held payments are reviewed by a person.

## Support

**How do I get help?** Through the help centre in the dashboard or the contact form on the website.

**What if I have a complaint?** Complaints follow a formal process and are always reviewed by a person.
