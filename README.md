# Bookkeeping Cleanup — Stripe Checkout Page

> Single-page checkout for €400-500 NL / £350-500 UK cleanup.
> Country toggle, price update, "start checkout" CTA.
> Open the index.html in any browser.

## Current state

The page is a working **static HTML page** with:
- Country toggle (NL/UK)
- Price display that updates per country
- FAQ section (6 common objections handled)
- Badges (Xero OAuth, GDPR, MTD-for-ITSA, NL BTW, 5-day turnaround)
- "Start checkout" button that opens a mailto: to request a Stripe checkout link

## What's needed to go live (3 steps)

### Step 1: Wire up Stripe Checkout (server side)

Replace the `startCheckout()` JavaScript function with a real Stripe Checkout integration. The flow is:

1. User clicks "Start checkout"
2. Frontend POSTs to a server endpoint: `{ country, email }`
3. Server creates a Stripe Checkout Session:
   ```python
   import stripe
   stripe.api_key = STRIPE_SECRET_KEY
   session = stripe.checkout.Session.create(
       payment_method_types=['card'],
       line_items=[{
           'price_data': {
               'currency': 'eur' if country == 'NL' else 'gbp',
               'unit_amount': 45000 if country == 'NL' else 40000,  # in cents/pence
               'product_data': {'name': 'Bookkeeping Cleanup (12 months)'},
           },
           'quantity': 1,
       }],
       mode='payment',
       success_url='https://your-domain.com/success',
       cancel_url='https://your-domain.com/cancel',
   )
   return { 'url': session.url }
   ```
4. Frontend redirects to `session.url`

### Step 2: Host the page

Free options:
- **GitHub Pages**: push to a `gh-pages` branch, page is live at `username.github.io/repo-name`
- **Netlify**: drag-and-drop the folder, free tier covers this
- **Vercel**: similar, free tier
- **Cloudflare Pages**: same

### Step 3: Add webhook for payment confirmation

When Stripe sends the `checkout.session.completed` webhook to your server:
1. Verify the signature
2. Mark the order as paid
3. Email the user the bank-statement upload instructions
4. Email yourself to start the cleanup
5. Send to your CRM / Notion / spreadsheet

The webhook handling is ~20 lines of Python. Sample in the boilerplate at the bottom.

## What's already done

- ✅ Page layout (Tailwind-free, custom CSS)
- ✅ Country toggle (NL/UK)
- ✅ FAQ section (6 questions, real answers based on the 3 case studies)
- ✅ Mobile-responsive
- ✅ Trust badges
- ✅ Clear price + scope

## What's NOT done (intentionally)

- ❌ No real Stripe integration (placeholder mailto: for now)
- ❌ No analytics (no Plausible, no Google Analytics)
- ❌ No email capture (no Mailchimp, no ConvertKit)
- ❌ No A/B testing (one page, one message)
- ❌ No domain (uses the repo URL for now)

These are all 5-30 min additions. I can build them in subsequent tasks.

## Files in this repo

- `index.html` — the page itself (single file, ~20KB)
- `README.md` — this file
- `STRIPE_INTEGRATION.md` — full Stripe wiring guide (TBD)

## Pricing strategy

The current price is **€450 NL / £400 UK**. This is a 60-70% discount vs the typical accountant cleanup quote of €1,500-3,000. The price is set to be:
- Above cost (my time + the value delivered)
- Below alternative (accountant hourly rate × 4-8 hours)
- At a level where 1 customer per day = €135K/year run-rate

If the conversion rate is low (<2%), the price is too high. If it's high (>10%) and I'm capacity-constrained, raise to €600-800 NL / £500-700 UK.

The price does NOT include ongoing monthly bookkeeping. That's a separate €100-200/mo upsell (handled by the user's accountant, not by us).

## Why this exists

This is the **conversion mechanism** for the entire bookkeeping-cleanup funnel. The case studies, the trial tool, the partner outreach, the Xero app — all of these generate demand. This page converts that demand into paid customers.

Without this page, the funnel ends at "interested buyer asks for pricing." With it, the buyer pays and the order lands in my queue.

The first version is intentionally simple: one page, one product, one CTA. Add complexity only when conversion data shows it's needed.
