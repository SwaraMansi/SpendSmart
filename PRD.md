# Mini PRD: Shorter business card application

**Problem:** Many businesses start or consider a card application but do not submit it.

**User:** Owner or finance manager of a business.

**User stories**
1. As a finance manager, I want a shorter form so that I can finish it quickly.
2. As an applicant, I want to save my progress so that I can return later.
3. As a product analyst, I want drop-off by stage so that I know what to fix.

**Proposed feature:** Shorter form with save and resume. (The demo's A/B test covers only the shorter form.)

**Success metrics:** Submit rate (primary), time to complete, approval rate (guardrail).

**Test plan:** Randomly split applicants into A (old) and B (new). Fix sample size and duration before starting.

**Untested idea for the pre-start drop-off:** Add a brief eligibility check before the application starts. Explain the basic requirements, ask only the minimum questions needed to check likely eligibility, and offer a clear next step to people who do not qualify. The hypothesis is that setting expectations before the form may reduce visits that do not become starts; this has not been tested or validated and should be user-tested before implementation.

**Next step:** Interview 5 users, validate the eligibility-check concept with users, then design a real-traffic experiment with a pre-agreed sample size and duration.

**Limitation:** All current data is synthetic, with the B uplift built in. It shows the method, not real impact.
