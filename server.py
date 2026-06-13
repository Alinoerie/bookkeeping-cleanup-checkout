"""
Stripe Checkout server endpoint — production-grade.
Companion to the static checkout page at github.com/Alinoerie/bookkeeping-cleanup-checkout

When a user clicks "Start the free 100-transaction trial →" on the static page,
they actually want to pay for the full cleanup. This Flask endpoint creates a
Stripe Checkout Session and redirects them to the Stripe-hosted payment page.

Setup:
    pip install flask stripe
    export STRIPE_SECRET_KEY=sk_test_...
    export STRIPE_PUBLISHABLE_KEY=pk_test_...  # for client-side if needed
    export DOMAIN=https://your-domain.com
    python3 server.py
"""
import os, json, secrets
from flask import Flask, request, jsonify, redirect
import stripe

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", secrets.token_hex(32))

stripe.api_key = os.environ.get("STRIPE_SECRET_KEY")
if not stripe.api_key:
    print("ERROR: STRIPE_SECRET_KEY not set in env")
    print("Get one at https://dashboard.stripe.com/test/apikeys")

DOMAIN = os.environ.get("DOMAIN", "http://localhost:5000")

# Pricing (in cents/pence to avoid float math)
PRICES = {
    "NL_cleanup": {
        "amount": 45000,  # €450 in cents
        "currency": "eur",
        "name": "Bookkeeping Cleanup (NL) — 12 months",
        "description": "12 maanden boekhouding opgeschoond. 5 werkdagen levertijd. Uw boekhouder tekent.",
    },
    "UK_cleanup": {
        "amount": 40000,  # £400 in pence
        "currency": "gbp",
        "name": "Bookkeeping Cleanup (UK) — 12 months",
        "description": "12 months of cleaned-up books. 5 working day turnaround. Your accountant signs.",
    },
    "NL_rush": {
        "amount": 55000,
        "currency": "eur",
        "name": "Bookkeeping Cleanup (NL) — RUSH (3-day turnaround)",
        "description": "12 maanden boekhouding, 3 werkdagen levertijd. Voor als de BTW-deadline nadert.",
    },
    "UK_rush": {
        "amount": 50000,
        "currency": "gbp",
        "name": "Bookkeeping Cleanup (UK) — RUSH (3-day turnaround)",
        "description": "12 months of cleaned-up books, 3 working day turnaround. For when Self Assessment deadline is approaching.",
    },
    "monthly_NL": {
        "amount": 15000,
        "currency": "eur",
        "name": "Monthly Bookkeeping Maintenance (NL) — per month",
        "description": "Doorlopende maandelijkse boekhouding-onderhoud. Nooit meer 12 maanden achter.",
        "recurring": {"interval": "month"},
    },
    "monthly_UK": {
        "amount": 12500,
        "currency": "gbp",
        "name": "Monthly Bookkeeping Maintenance (UK) — per month",
        "description": "Ongoing monthly bookkeeping maintenance. Never fall 12 months behind again.",
        "recurring": {"interval": "month"},
    },
}


@app.route("/create-checkout-session", methods=["POST"])
def create_checkout():
    """Create a Stripe Checkout Session and return the URL."""
    if not stripe.api_key:
        return jsonify({"error": "Stripe not configured"}), 500
    
    data = request.get_json() or request.form
    product = data.get("product", "NL_cleanup")
    customer_email = data.get("email", "").strip()
    
    if product not in PRICES:
        return jsonify({"error": f"Unknown product: {product}. Valid: {list(PRICES)}"}), 400
    
    price = PRICES[product]
    
    try:
        # Build line items
        line_items = [{
            "price_data": {
                "currency": price["currency"],
                "unit_amount": price["amount"],
                "product_data": {
                    "name": price["name"],
                    "description": price["description"],
                },
            },
            "quantity": 1,
        }]
        
        # Build checkout session params
        session_params = {
            "mode": "subscription" if "monthly" in product else "payment",
            "line_items": line_items,
            "success_url": f"{DOMAIN}/success?session_id={{CHECKOUT_SESSION_ID}}",
            "cancel_url": f"{DOMAIN}/cancel",
            "metadata": {
                "product": product,
                "source": "cleanup-import-checkout",
            },
        }
        
        if customer_email:
            session_params["customer_email"] = customer_email
        
        # For subscriptions, allow customer to manage in Stripe portal
        if "monthly" in product:
            session_params["subscription_data"] = {
                "metadata": {"product": product},
            }
        
        checkout_session = stripe.checkout.Session.create(**session_params)
        return jsonify({"url": checkout_session.url, "id": checkout_session.id})
    except stripe.error.StripeError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/webhook", methods=["POST"])
def webhook():
    """Handle Stripe webhooks for payment confirmation."""
    if not stripe.api_key:
        return jsonify({"error": "Stripe not configured"}), 500
    
    payload = request.get_data()
    sig_header = request.headers.get("Stripe-Signature", "")
    webhook_secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
    
    try:
        if webhook_secret:
            event = stripe.Webhook.construct_event(
                payload, sig_header, webhook_secret
            )
        else:
            # Dev mode: trust the payload
            event = json.loads(payload)
    except (ValueError, stripe.error.SignatureVerificationError) as e:
        return jsonify({"error": f"Webhook error: {e}"}), 400
    
    # Handle the event
    event_type = event.get("type", "")
    
    if event_type == "checkout.session.completed":
        session = event["data"]["object"]
        product = session.get("metadata", {}).get("product", "unknown")
        customer_email = session.get("customer_details", {}).get("email", "")
        amount_total = session.get("amount_total", 0)
        currency = session.get("currency", "").upper()
        
        # TODO: Save to your order DB, send confirmation email
        # For now, just log
        print(f"✓ Payment received: {product} for {customer_email} — {amount_total/100} {currency}")
        
        # Send yourself an email/Slack notification
        # send_notification(f"New order: {product} from {customer_email} for {amount_total/100} {currency}")
    
    elif event_type == "invoice.payment_succeeded":
        # Recurring payment succeeded
        invoice = event["data"]["object"]
        customer_email = invoice.get("customer_email", "")
        amount = invoice.get("amount_paid", 0)
        print(f"✓ Recurring payment: {customer_email} — {amount/100}")
    
    elif event_type == "customer.subscription.deleted":
        # Subscription cancelled
        sub = event["data"]["object"]
        customer_email = sub.get("customer_email", "")
        print(f"⚠ Subscription cancelled: {customer_email}")
    
    return jsonify({"received": True})


@app.route("/success")
def success():
    """Stripe redirects here after successful payment."""
    session_id = request.args.get("session_id", "")
    return f"""
<!DOCTYPE html>
<html>
<head><title>Payment received — Cleanup Import</title></head>
<body style="font-family: -apple-system, sans-serif; max-width: 600px; margin: 60px auto; padding: 20px; text-align: center;">
  <h1 style="color: #1e3a8a;">Thank you!</h1>
  <p style="font-size: 18px;">Your payment has been received. You'll get a confirmation email within 5 minutes with the next steps:</p>
  <ol style="text-align: left; max-width: 400px; margin: 0 auto;">
    <li>Upload your 12 months of bank statements (CSV from your bank)</li>
    <li>I'll deliver the cleanup in 5 working days</li>
    <li>Send to your boekhouder/accountant for 30-60 min sign-off</li>
  </ol>
  <p style="margin-top: 40px; color: #64748b;">Session ID: {session_id}</p>
  <p><a href="https://github.com/Alinoerie/bookkeeping-cleanup" style="color: #1e3a8a;">View the open-source pipeline</a></p>
</body>
</html>
"""


@app.route("/cancel")
def cancel():
    return """
<!DOCTYPE html>
<html>
<body style="font-family: -apple-system, sans-serif; max-width: 600px; margin: 60px auto; padding: 20px; text-align: center;">
  <h1>Payment cancelled</h1>
  <p>No charge was made. The cleanup service is still available — you can try again anytime.</p>
  <p><a href="https://github.com/Alinoerie/bookkeeping-cleanup-trial">Try the free 100-transaction trial instead</a></p>
</body>
</html>
"""


@app.route("/health")
def health():
    return jsonify({
        "status": "ok" if stripe.api_key else "stripe_not_configured",
        "products": list(PRICES.keys()),
        "domain": DOMAIN,
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
