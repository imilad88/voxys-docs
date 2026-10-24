# Add-ons & Features — Reassessment + Self-Serve Config Plan

> The principle (your insight, formalized):
> 1. An **add-on** is a billing PRODUCT — a named bundle. It is **not** a feature flag.
> 2. A **feature** is a scoped capability, and it is only *complete* when a self-serve user can
>    **configure** it. A feature that only "happens" in a conversation with no settings screen is
>    a behavior missing its core.
> 3. Buying an add-on activates its bundle of feature flags; the user then configures each feature.

---

## 1. The clean model (add-on ≠ feature flag)

Today `ecommerce` and `healthcare` are **overloaded** — they're both add-on keys *and* feature-flag
names. Split them cleanly:

- **Add-ons** (billing bundles, in `Account::ADDON_FEATURES`) — `ecommerce`, `healthcare`. NOT flags.
- **Features** (scoped flags, each with a config screen) — listed below.
- Each add-on **bundles** its features; integration/UI visibility gates on the **scoped flags**, not on
  the parallel `commerce_platforms` list (that becomes billing-only).

---

## 2. Feature config audit — what exists vs the missing core

### E-commerce add-on → bundles:

| Feature (scoped) | What it does | Config screen | Status |
|---|---|---|---|
| `whatsapp_catalog` | Catalog + product authoring | Catalog editor + **Products** page | ✅ exists |
| store connectors | Connect Salla/Zid/Woo/Magento/Salesforce | Settings → **Integrations** | ✅ exists (gating to fix) |
| `commerce_orders` | Cart → order → **payment link** | — | ❌ **missing core** |
| `cod` | Cash-on-delivery confirmation | — | ❌ missing |
| `abandoned_cart` | Recovery of abandoned carts | — | ❌ missing |

**The missing cores here:**
- **Merchant payment gateway** — the biggest gap. Payment links today come *only* from a connected
  store's own checkout (Salla `urls.checkout`, Woo `payment_url`, Magento `/checkout/cart`). A
  **no-store merchant** (clinic, manual products) has **no way to collect payment / generate a payment
  link**. There is no merchant-gateway config anywhere.
- **Abandoned-cart rules** — `AbandonedCartPollJob` runs, but there's no config for *delay* ("fire
  after X hours"), *template* ("which message goes out"), *caps*, or *quiet hours*.
- **COD rules** — the order path supports online-vs-COD, but no config for enabling COD, the confirm
  flow, or an order-value threshold.

### Healthcare add-on → bundles:

| Feature (scoped) | What it does | Config screen | Status |
|---|---|---|---|
| `appointments` | Services, providers, schedules, **reminders** | Settings → **Appointments** (Services / Providers / Schedules / Reminders / Sync / Terminology) | ✅ **complete** |
| FHIR / EMR connector | Sync with hospital systems | Settings → **Integrations** → FHIR | ✅ exists |
| `patient_file` | Medical fields in the conversation sidebar | — | ❌ missing core |

**The missing core here:**
- **Patient File** fields are a **hardcoded list** read from contact attributes. The clinic can't define
  *which* fields/criteria appear (no custom medical fields, no config). Appointment reminders, by
  contrast, *are* configurable (`hours_before`) — so healthcare is mostly complete; only the patient
  file lacks its config.

---

## 3. The build plan (prioritized phases)

### Phase 0 — Architecture cleanup (foundation)
- Make add-ons pure bundles; rename the overloaded `ecommerce`/`healthcare` *feature* flags to scoped
  names (`commerce_orders`, `patient_file`, etc.); update the few gate checks.
- Decouple integration visibility from `commerce_platforms` → gate on the scoped feature flag (so
  "enable the feature → see the connector" holds; `commerce_platforms` stays for billing only).
- Outcome: enabling features behaves predictably; add-on = product, feature = scope.

### Phase 1 — Commerce Settings page (Settings → Commerce)
Per-account config (one screen, grouped):
- **Abandoned-cart recovery:** enable, delay (1h/3h/24h), template picker, max nudges + spacing, quiet hours.
- **COD:** enable, confirmation flow ("reply YES"), order-value threshold, require-address toggle.
- **Checkout:** default payment mode (online vs COD), currency display, order-status messages.
- Wires the existing engine (`AbandonedCartPollJob`, order adapters) to read these settings.

### Phase 2 — Merchant Payments config (the biggest missing core)
- A **Payments** settings screen where the merchant connects *their* gateway to collect from *their*
  customers: Tap / MyFatoorah / Stripe / PayPal / a manual static link.
- A unified `payment_link(order)` that uses the connected gateway for **no-store** merchants (and keeps
  using the store checkout for store-connected ones).
- Unblocks the whole catalog→cart→pay flow for clinics / manual-product businesses.

### Phase 3 — Patient File config
- Let the clinic define the medical fields/criteria shown (custom fields), instead of the hardcoded list.
- Small: a field-config screen + render `patient_file` from it.

---

## 4. Net
After this, every feature inside an add-on has a self-serve config screen, and the add-on is purely the
billing bundle that switches the feature flags on. The "incomplete" features (payment link,
abandoned-cart, COD, patient file) get their missing cores — the configuration that makes them usable
by the customer without us touching the database.

**Suggested order:** Phase 0 (foundation) → Phase 2 (merchant payments — highest user value, unblocks
the no-store commerce we already built) → Phase 1 (commerce settings) → Phase 3 (patient file).
