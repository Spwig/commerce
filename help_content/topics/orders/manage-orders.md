---
slug: manage-orders
title_i18n_key: Managing Orders
category: orders-shipping
component: orders
keywords:
  - orders
  - order management
  - fulfillment
  - shipping
  - status
  - refund
  - partially paid
  - part payment
  - cancel
  - shipment
  - tracking
url_patterns:
  - /admin/orders/order/
  - /admin/orders/order/\d+/change/
related:
  - setup-shipping
published: true
---

This guide covers everything you need to manage customer orders — from reviewing new orders to processing shipments and handling refunds.

## Order List

Navigate to **Orders > All Orders** in the sidebar to see all orders. The list shows each order's number, status, customer, total, and date.

![Order list](/static/core/admin/img/help/manage-orders/order-list.webp)

Use the filters at the top to narrow down orders by status, date range, or search by order number or customer name.

## Order Detail

Click any order to open its detail page. Here you'll find everything about the order organized into clear sections.

![Order detail](/static/core/admin/img/help/manage-orders/order-detail.webp)

### Order Information

The top section shows:

- **Order Number** — The unique identifier for this order
- **Status** — Current order status (Pending, Processing, Shipped, Delivered, Cancelled, Refunded)
- **Payment** — Payment status (Unpaid, Partially Paid, Paid, Refunded, Partially Refunded, Failed, Pending)
- **Source** — How the customer arrived: Direct, Referral, Email, Social Media, Loyalty Program, Organic Search, UTM Campaign
- **Test** — A TEST badge appears on orders placed through sandbox/test payment accounts
- **Customer** — Name and email of the customer who placed the order
- **Created** — When the order was placed

If you change an order's customer by typing an email address, Spwig matches it in any letter case and gives the order to the customer's full account only when that customer has confirmed the address. Otherwise it uses the checkout guest record for that address, or makes one. This stops someone who signed up with another person's address from receiving that person's orders.

### Order Items

The items section lists everything the customer ordered:

- Product name and SKU
- Quantity ordered
- Unit price and line total
- Any applied discounts

### Payment Details

Shows the payment method used, transaction ID, and payment status. For orders awaiting payment, you can track the payment gateway status here.

#### Partially paid orders

An order is **Partially Paid** when a payment arrived but doesn't cover the total. This usually means that a gift card or store credit counted towards the order is no longer available for it, for example because the customer changed their cart and used it for a newer order. **Amount Paid** shows what you have received.

Don't ship the order yet. Open its notes to see how much is still owed, then do one of the following:

- **Collect the rest** — Arrange the missing amount with the customer. When you have it, click **Mark as Paid** and record how it was paid.
- **Refund the payment** — Refund it in the Spwig Merchant app.

You'll find these orders under **Awaiting payment** at the top of the order list.

#### Notes about unusual payments

Spwig adds a private note to an order when a payment needs your attention. Customers can't see these notes. You get one when:

- an order is only partly paid
- a payment arrives for an order that was already cancelled
- a payment arrives for an order that the customer had replaced with a newer one
- a second payment arrives for an order that was already paid. Refund this one in your payment provider's dashboard, because it isn't part of the order's payments in Spwig.

### Shipping Address

The customer's delivery address. If the billing address differs, both are shown.

The shipping method the customer chose, such as express delivery or local pickup, is shown next to the shipping cost in the order totals. Orders placed before Spwig 1.9.1 don't show it.

## Order Lifecycle

Orders typically move through these statuses:

1. **Pending** — New order received, awaiting payment confirmation
2. **Processing** — Payment confirmed, preparing for shipment
3. **Shipped** — Order dispatched with tracking information
4. **Delivered** — Customer received the order
5. **Cancelled** — Order cancelled before fulfillment
6. **Refunded** — Order has been refunded

## Processing an Order

### 1. Review the Order

Check that:

- Items and quantities are correct
- Shipping address is complete
- Payment has been received
- Any customer notes are addressed

### 2. Create a Shipment

To ship the order:

1. Click **Create Shipment** on the order detail page
2. Select which items to include (for partial shipments, select only some items)
3. Choose the shipping carrier and service
4. Enter the tracking number
5. Click **Save Shipment**

The order status automatically updates to **Shipped** and the customer receives a shipping notification email with tracking information.

### 3. Mark as Delivered

Once the customer confirms delivery or the tracking shows delivered, update the status to **Delivered**.

## Order Actions

### Adding Notes

Add internal notes or customer-visible messages:

1. Scroll to the **Notes** section on the order detail page
2. Type your message
3. Choose whether it's an internal note (staff only) or a customer notification
4. Click **Add Note**

Customer-visible notes trigger an email notification.

### Processing a Refund

You can refund an order in three places:

- **In the Spwig Merchant app** — Open the order and refund all of it or an amount. The money goes back the way it was paid: first to gift cards and store credit, then to the card or payment provider.
- **At the till** — Refund all of the order or single items. The cashier can hand out cash, or send the money back to the card, gift card or payment provider it came from.
- **In the admin** — Go to **Orders > Refunds**. Use this to finish refunds, and to record the ones you have paid yourself.

Spwig counts all of them together, so you can't pay back more than the customer paid. The customer gets an email for each refund. If you refund all of an order before you ship it, its status changes to **Refunded** and its items can be sold again.

Refund online payments in Spwig, not in your payment provider's dashboard. Spwig doesn't see refunds you make there.

#### Recording a refund you paid yourself

Do this if you paid the customer back outside Spwig, for example by bank transfer or on a separate card terminal:

1. Go to **Orders > Refunds** and click **Add Refund**
2. Choose the order, the reason and the amount
3. Set the status to **Completed**
4. Save

#### If the payment provider doesn't answer

Sometimes it isn't clear whether the provider has paid a refund, for example because the connection broke. The refund then stays in **Processing**, and Spwig tells you what to do:

- **Refund the same amount again.** Spwig finishes the same refund, and the customer isn't paid twice. This works for 20 hours with most providers.
- **Or look in the provider's dashboard.** Then go to **Orders > Refunds**, select the refund, and choose the action that says whether the provider has paid it.

Until then, you can't make another refund for this order.

### Cancelling an Order

To cancel:

1. Click **Cancel Order**
2. Select a cancellation reason
3. Choose whether to restock the items
4. Confirm

The customer is notified automatically and a refund is initiated if payment was already taken.

Items that you haven't shipped yet can be sold again straight away. If you cancelled by mistake, set the order back to **Pending** or **Processing**, and Spwig reserves its items again. If too few are left by then, the order gets a private note.

If the order is unpaid, Spwig also cancels the payment with your payment provider, so the customer can't pay for it any more. The items go back into stock, and gift cards can be used again. Voucher codes can be used again once the provider has confirmed that the payment is cancelled. If the payment arrived just before you cancelled, Spwig tells you and keeps the order.

### Orders That Are Never Paid

Some customers start an online payment and don't finish it. Spwig cancels these orders about 24 hours after the payment was started, so that the items and voucher codes are free again. It only does this when the payment provider confirms that the order can no longer be paid. Orders waiting for cash or a bank transfer are never cancelled automatically.

## Bulk Actions

From the order list, you can select multiple orders and apply bulk actions:

- **Mark as Processing / Shipped / Delivered / Cancelled** — Move orders to the selected status at once
- **Mark as Paid / Unpaid / Payment Pending** — Update payment status across multiple orders simultaneously
- **Generate packing slips** — Create printable packing slips for selected orders
- **Generate commercial invoices** — Create commercial invoices (useful for international shipments)
- **Generate customs forms** — Create customs declaration forms for cross-border orders
- **Generate licenses** — Manually trigger license key generation for digital products

## Shipping Documents

Once a shipment has been created for an order, shipping documents become available in the **Documents** section on the order detail page:

- **Packing Slip** — Printable list of items in the shipment
- **Commercial Invoice** — Required for international orders
- **Customs Form** — Customs declaration for cross-border shipments

Documents can be downloaded as PDF from the order detail page, or generated in bulk from the order list.

## Order Notifications

Customers automatically receive emails at key stages:

- **Order confirmation** — Immediately after placing the order
- **Payment received** — When payment is confirmed
- **Shipping notification** — When a shipment is created (includes tracking link)
- **Delivery confirmation** — When marked as delivered

Configure email templates in **Settings > Email Configuration**.

## Tips

- Process orders daily to maintain fast shipping times.
- Use the status filters to focus on orders that need attention (Pending and Processing).
- Add internal notes to track any special handling requirements.
- For high-volume periods, use bulk actions to update multiple orders at once.
- Set up shipping rules to automate carrier selection based on order weight and destination.
