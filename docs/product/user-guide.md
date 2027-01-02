# User guide

**Draft, 2 January 2027.** Use synthetic data only.

The pilot helps BNCS staff record suppliers and products, check if they are ready for China, record what buyers need, and compare the two with fixed rules. It supports a decision. It does not make one.

## Roles

| Role | Can do |
|---|---|
| Commercial Analyst | Create and edit suppliers, products, evidence, assessments and requirements. Run matching |
| Reviewer | Review assessments, confirm an evidence failure, run matching and record the decision on a match |
| Platform Administrator | Manage users, record evidence conditions, see the full audit history |

A button that your role cannot use is hidden or disabled. The server also refuses the action.

## Sign in

Open the address you were given, normally `http://localhost:3000`. Sign in with your email and password. After several wrong attempts you have to wait before trying again.

## The journey

### 1. Record a supplier (Analyst)

1. Open **Supplier Registry** and select **New Supplier Draft**.
2. Enter what you know and save. A Draft may be incomplete.
3. Select **Edit** to correct it later.
4. Select **Manage**, then **Mark as Complete**. This needs the legal name, the country of registration and the supplier type.

Only Complete suppliers take part in matching. **Archive** takes a supplier out of use without deleting it.

### 2. Add products (Analyst)

1. In the supplier's window open **Product Catalogue** and add a product.
2. Choose the product type: cumin seeds or black pepper. Matching compares it exactly.
3. Enter quantity, price, capacity and lead time, each with its unit. The system never converts a unit or a currency.
4. Leave the origin empty if you do not know it. It is then shown as "Not provided".
5. You may enter the name and a short description in Chinese. The system does not translate. New or changed text is marked *Provided – unreviewed*.

### 3. Add evidence (Analyst)

1. In the supplier's window open **Evidence & Documents** and select **Add Evidence**.
2. Choose whether it is about the supplier or about one product.
3. Enter the document type and a reference. Files cannot be uploaded; keep the document elsewhere.
4. For a laboratory report, enter the test date and the lot. A report counts for 90 days from its test date, and only for that lot.
5. Record the condition of the evidence, with a reason. Until then it proves nothing in matching.

The **Evidence** page lists all evidence.

**Reviewer:** if a document clearly fails, select **Confirm Failure** next to it and choose the requirement. This cannot be undone.

### 4. Check readiness for China

1. **Analyst:** open **China Readiness**, select **Initiate New Assessment** for a supplier and its product, and answer the 18 questions.
2. Submit it. The screen names required answers that are missing. Question CR-05 may stay open here.
3. **Reviewer:** start the review, then record *Ready for Matching*, *Information Required* or *Not Currently Eligible*, with notes.

*Ready for Matching* is refused while CR-05 has no answer, or while evidence linked to CR-14 is missing, expired or disputed. "None" is a valid answer to CR-05. You cannot review an assessment that you submitted.

### 5. Record a buyer requirement (Analyst)

1. Open **Buyer Requirements** and select **Capture Requirement**.
2. Enter the buyer, title, market, product type, specifications, quantity and delivery place. Price limits are optional; currency starts as USD and price basis as FOB.
3. For each document the buyer needs, choose the accepted level and say if a self-declaration is enough.
4. Save it as Draft. Then select **Manage** and **Promote to Ready for Matching**. The screen names what is missing.

The system checks only that the delivery place is filled in. It does not check that the place is in China.

Any change to a Ready requirement returns it to Draft, except a change to the owner or the notes. Then promote it again.

### 6. Run matching (Analyst or Reviewer)

Open **Match Desk**, choose a Ready requirement and select **Execute Candidate Match Run**.

| Result | Meaning |
|---|---|
| Eligible | Every mandatory rule passed |
| Information Required | No rule failed, but something is unknown |
| Not Eligible | At least one mandatory rule failed |
| Not Included | The candidate was not checked. The reason is shown |

The order is neutral. It is not a ranking. Open a candidate to see the reason for each finding.

**Today no live result can be Eligible.** Specifications cannot be compared until BNCS completes its checks and the product attributes are switched on.

If a run fails, you see an error reference and no results. Select **Retry Match Run** after the problem is solved.

### 7. Record the decision (Reviewer)

Open a candidate and choose *Accept for Follow-up*, *Hold for Information* or *Reject*, with a reason. Accept works only for an Eligible result, and only if nothing has changed since the run. If something has changed, run matching again.

## Dashboard, reports and audit

- **Dashboard:** counts from stored records. Each product counts once, by its latest review. Earlier reviews are in a separate section.
- **Reports & Insights:** the audit history, with who did what and when, and an export. Nobody can change it in the application. What you see depends on your role.
- **Opportunities (Phase 2):** not built. The screen is only a placeholder.

## Messages

| Message | What to do |
|---|---|
| The version has changed (409) | Reload it and make your change again |
| Input validation failed | Correct the fields that are named |
| Access Restricted | Your role does not allow this. Ask an Administrator if that is wrong |
| You are signed out | Sign in again |

More limits are in the [known limitations](../governance/known-limitations.md).
