# Bookkeeping Cleanup — Stripe Checkout Backend

> Server-side companion to the static checkout page.
> Creates Stripe Checkout Sessions, handles webhooks, serves success/cancel pages.

## Quick start

```bash
# 1. Get Stripe API keys
#    https://dashboard.stripe.com/test/apikeys
export STRIPE_SECRET_KEY=sk_test_...

# 2. Set up webhook (production)
#    https://dashboard.stripe.com/webhooks
#    Add endpoint: https://your-domain.com/webhook
#    Select events: checkout.session.completed, invoice.payment_succeeded, customer.subscription.deleted
export STRIPE_WEBHOOK_SECRET=whsec_...

# 3. Set domain
export DOMAIN=https://your-domain.com

# 4. Install + run
pip install flask stripe
python3 server.py
```

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | /create-checkout-session | Create a Stripe Checkout Session, return URL |
| POST | /webhook | Handle Stripe events (payment confirmation, subscription lifecycle) |
| GET | /success | Stripe redirects here on successful payment |
| GET | /cancel | Stripe redirects here on cancelled payment |
| GET | /health | Service health check |

## Products supported

| Product ID | Description | Currency | Amount | Recurring? |
|---|---|---|---|---|
| `NL_cleanup` | NL ZZP'er 12-month cleanup | EUR | €450 | No |
| `UK_cleanup` | UK sole trader 12-month cleanup | GBP | £400 | No |
| `NL_rush` | NL rush 3-day turnaround | EUR | €550 | No |
| `UK_rush` | UK rush 3-day turnaround | GBP | £500 | No |
| `monthly_NL` | NL monthly bookkeeping maintenance | EUR | €150/mo | Yes |
| `monthly_UK` | UK monthly bookkeeping maintenance | GBP | £125/mo | Yes |

To add a new product, edit the `PRICES` dict in `server.py`.

## Frontend integration

The static checkout page (`../index.html`) submits a POST request to this endpoint:

```javascript
// In the static page, replace the mailto: with:
const response = await fetch('/create-checkout-session', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    product: country === 'NL' ? 'NL_cleanup' : 'UK_cleanup',
    email: email,
  })
});
const { url } = await response.json();
window.location.href = url;  // Redirects to Stripe-hosted checkout
```

## Webhook handling

The server handles:
- `checkout.session.completed` — one-time payment received
- `invoice.payment_succeeded` — recurring payment succeeded
- `customer.subscription.deleted` — subscription cancelled

The current handler is a stub that logs to stdout. To make it production-ready:
1. Add a database (Postgres) to track orders
2. Send a confirmation email to the customer
3. Send a notification to your team (Slack, email, etc.)
4. Trigger the cleanup workflow (auto-fetch CSV from user-uploaded link, run pipeline, send to user)

## Deployment

### Local dev
```bash
python3 server.py
# Health check: curl http://localhost:5000/health
# Test: curl -X POST http://localhost:5000/create-checkout-session -H "Content-Type: application/json" -d '{"product": "UK_cleanup", "email": "test@example.com"}'
```

### Production
```bash
# Option 1: Fly.io
fly launch
fly secrets set STRIPE_SECRET_KEY=sk_live_...
fly secrets set STRIPE_WEBHOOK_SECRET=whsec_...
fly secrets set DOMAIN=https://your-domain.com
fly deploy

# Option 2: Render
# Connect GitHub repo, set env vars, deploy

# Option 3: Railway
# Connect GitHub repo, set env vars, deploy
```

## What's missing for production

- [ ] Database for orders/subscriptions (Postgres)
- [ ] Customer email confirmations (SendGrid, Mailgun, or Resend)
- [ ] Internal team notifications (Slack webhook)
- [ ] Order fulfillment automation (trigger the cleanup pipeline after payment)
- [ ] User account creation (so they can log in and see their order history)
- [ ] Refund handling
- [ ] Tax/VAT calculation per customer country
- [ ] GDPR-compliant data retention (auto-delete after 7 years)

## Why this is a separate server from the static checkout page

The static page is just a marketing landing + form. The server is the payment processing. Separating them means:
- The static page can be hosted for free on GitHub Pages / Netlify / Cloudflare Pages
- The server can be a small, cheap Python app on Fly.io / Render / Railway
- The static page can be cached, the server scales to actual checkout volume
- A security incident on the server doesn't affect the marketing page

## Related repos

- Static checkout page: https://github.com/Alinoerie/bookkeeping-cleanup-checkout
- Cleanup pipeline: https://github.com/Alinoerie/bookkeeping-cleanup
- Free trial tool: https://github.com/Alinoerie/bookkeeping-cleanup-trial
- Buyer landing: https://github.com/Alinoerie/bookkeeping-cleanup-landing
- Boekhouder partner landing: https://github.com/Alinoerie/bookkeeping-cleanup-partners

## License

MIT. Use it, modify it, sell the output.
