# Support, presence, treasury tracking and monthly request leaders

Implemented and locally validated on 17 October 2026.

## Support and presence

- All account roles can open **Messages & support** or the floating **Messages** box.
- Each non-administrator has a private conversation with the shared administrator support inbox. Administrators can start a conversation from **Users & roles → Chat** or search the inbox. Users cannot retrieve, send to, or mark another user's conversation as read.
- Messages are stored in the database. The interface supports unread counts, sent/seen states, draft retention while switching conversations, duplicate-send protection for network retries, contact pagination, and earlier-message loading. Message bodies render as text.
- Visible conversations poll every 5 seconds; unread/contact information polls every 15 seconds. CSRF and account checks protect writes. These intervals have per-user endpoint rate limits separate from the existing list-refresh limits.
- A visible signed-in tab sends a heartbeat every 25 seconds. An account is **Active now** if at least one session has been seen within 75 seconds. Logging out ends that session immediately; other active sessions remain online. Closed, hidden or disconnected tabs expire naturally. Presence indicates recent activity, not continuous guaranteed availability.
- **Users & roles** displays account status separately from presence. Disabled accounts cannot send messages or appear online.

## Government workflow and allocation basis

Primary source: [Republic Act No. 7160, Section 164, Official Gazette](https://officialgazette.gov.ph/1991/10/10/republic-act-no-7160/), checked on 17 October 2026. The [Supreme Court E-Library text](https://elibrary.judiciary.gov.ph/thebookshelf/showdocs/2/53542) corroborates the same provision.

- Section 164(b) provides for deputized, bonded barangay treasurers to collect community tax within their jurisdictions.
- Section 164(c) allocates community tax collected through barangay treasurers equally between that barangay and the municipality. Tax collected directly by the municipal treasurer accrues to the municipality.
- Section 164(a) also provides for a national portion covering actual certificate printing, distribution and related expenses. The application does not invent a percentage or per-certificate cost. An administrator must record the documented amount and its official reference when applicable; zero is shown as **No cost recorded**.
- The software applies the 50/50 rule to the local proceeds after the documented national cost. Odd centavos round the barangay share to the nearest centavo; the municipality receives the exact remainder, preserving the total.
- The actual collecting treasury determines allocation. The resident's address and the issuing office do not automatically determine it. This records the statutory allocation rule; specific Aborlan collection authority, cost schedules and remittance documents must come from the treasurer's records.

### Operating steps

1. Process and confirm payment through the existing office workflow.
2. An administrator opens **Treasury & remittances → View / reconcile** for the payment.
3. Select the actual collecting treasury, enter the assessed tax proceeds, and record any documented national cost and cost reference. The collecting-office selector deliberately starts unselected.
4. Save the allocation. Allocation alone does not mark money as received. Historical confirmed payments remain unallocated until their actual collection details are entered.
5. Record each actual treasury acknowledgment or credited/retained share, with receiving treasury, amount, date, reference and receiving officer. Partial receipts leave the remaining share outstanding. References cannot be reused for the same payment/share.
6. The resident opens **Payments → View shares & receipts** to see the allocation, received amounts, balances and acknowledgment history. The read-only view refreshes with the existing live-page mechanism.
7. For an erroneous acknowledgment, enter a reason under **Correct an acknowledgment** and void it. The original record remains visible, its value is excluded from received totals, the balance is restored, and the action is audited.

The allocation itself is an immutable snapshot in this release. Recording the wrong collecting office requires an authorized database correction with an audit record; it is not silently editable. Receipt corrections use the supported void-and-reenter workflow.

The application records collection and acknowledgment evidence. It does not initiate bank transfers or independently confirm that money moved. Existing payment confirmation and application-issuance permissions remain office-scoped; allocation and acknowledgment writes require the administrator role.

### Totals and period definitions

- **Confirmed collections**: the sum of confirmed payments; submitted/rejected payments do not count.
- **Acknowledged by treasuries**: active acknowledgment amounts against those payments, separately available for barangay, municipal and national treasuries.
- **Awaiting acknowledgment**: allocated proceeds minus active acknowledgment amounts.
- **Unallocated / unapplied funds**: confirmed payments minus allocated tax proceeds. This includes historical payments without collection details and amounts paid above the assessment; excess payments are not split as community tax.
- Confirmed collections = acknowledged + awaiting acknowledgment + unallocated/unapplied funds.
- The admin month filter uses payment-confirmation dates in Asia/Manila. Totals include all acknowledgment dates for the selected payment cohort, rather than implying a cash-flow statement for receipt dates.
- Client totals cover all confirmed payments owned by that client. Table searches/status filters do not redefine those all-time totals.

## Monthly request leaders

**Admin overview → Most requested by barangay** lists all twelve months of the selected year and highlights the selected month (the current Manila month by default). It shows every tied leading barangay, the highest count and total barangay requests. Selecting a month updates the existing charts and ranking.

Counts use `submitted_at` and the issuing office's barangay; drafts and direct municipal-counter requests are excluded. Previously submitted requests still count if later cancelled or rejected. Multiple desks in the same barangay aggregate together. Empty months show no leader. Manila-time boundaries determine the reporting month. Existing charts retain issuance counts separately from submitted requests.

## Data and migration

Revision `f3a61017` follows `e2a71007` and creates only:

- `presence_sessions`
- `support_conversations`
- `support_messages`
- `payment_allocations`
- `remittance_receipts`

Run `flask --app run.py db upgrade` on each installation before starting the updated application. Avoid downgrading a populated release: downgrade removes these new history tables.

The local SQLite upgrade was first tested on a database copy and run twice to check repeatability. The actual workspace upgrade saved a SQLite backup in `instance/backups/`. Full row fingerprints of all six existing users, three applications, three payments and three cedula records matched before/after. No fictional chat, allocation or remittance data was inserted into the workspace database.

## Validation

- Automated suite: 48 tests, including two-way chat privacy, CSRF, duplicate retries, older history, multiple presence sessions, expiry/logout, statutory allocation, national cost validation, centavo rounding, excess-payment handling, partial acknowledgment, void history, over-remittance rejection, concurrent stale-balance protection, client ownership and monthly timezone/tie cases.
- Browser validation: 18 workflow checks plus 6 final checks using independent administrator/resident Chrome sessions, CSRF-enabled requests, actual chat exchange and seen updates, treasury allocation/partial acknowledgment, client live updates, monthly leaders, logout presence, desktop/mobile layouts, and the printable workflow. No JavaScript runtime errors.
- Browser fixtures and screenshots live only in `tmp/support-finance-qa/`; the QA server uses a separate database on port 5002.
- Editable flowchart: [SUPPORT_TREASURY_FLOW.mmd](SUPPORT_TREASURY_FLOW.mmd). Printable overview: [SUPPORT_TREASURY_FLOW.html](SUPPORT_TREASURY_FLOW.html).

Local tests do not establish deployment to a remote server or bank/treasury integration.
