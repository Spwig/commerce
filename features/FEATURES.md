# Spwig Features

> 270 features · 20 categories. Every entry is derived from real, code-verified capabilities. Auto-generated from the Spwig source code.

## Categories

- [Product Catalog](#product-catalog) (18)
- [3D Product Configurator](#3d-product-configurator) (3)
- [Cart & Checkout](#cart-checkout) (19)
- [Payments](#payments) (13)
- [Orders & Returns](#orders-returns) (8)
- [Shipping & Fulfillment](#shipping-fulfillment) (10)
- [Point of Sale](#point-of-sale) (21)
- [Subscriptions & Recurring](#subscriptions-recurring) (7)
- [Customer Analytics](#customer-analytics) (13)
- [Marketing & Growth](#marketing-growth) (42)
- [Email & Communications](#email-communications) (10)
- [Blog & Content](#blog-content) (12)
- [Design & Storefront](#design-storefront) (16)
- [Page Builder](#page-builder) (10)
- [Media Library](#media-library) (5)
- [Search & Discovery](#search-discovery) (6)
- [Internationalization](#internationalization) (12)
- [Agentic Commerce](#agentic-commerce) (6)
- [Enterprise & Security](#enterprise-security) (7)
- [Platform & Administration](#platform-administration) (32)

## Product Catalog

- **Back-in-Stock Alerts** — Customers subscribe to out-of-stock items and are notified once when the product is restocked.
- **Booking Products** — Sell appointments, classes, rentals, and events with availability checks, slot reservations, confirmations, rescheduling, cancellations, waitlists, and calendar invites.
- **Custom Fields** — Define and organize extra data fields, grouped per record type, on products, categories, orders, and customer profiles.
- **Customization Setup** — Merchants mark products as customizable and define their print surfaces, dimensions, templates, clipart, fonts, and editor toggles.
- **Design Fee Pricing** — Design cost is calculated from surfaces used, image uploads, clipart, and text, and carried into the cart price.
- **Digital Products** — Deliver purchased files through signed URLs with ownership, expiry, rate, and download-count checks, keeping paid assets in private storage.
- **Gift Cards** — Issue funded gift cards on purchase, redeem them against orders, use them as tender at checkout, and refund unused balances when an order is refunded.
- **License Key Management** — Generate and bulk-provision license keys, enforce device activation limits and expiry, mirror state to external providers, and dispatch license webhooks.
- **Multi-Warehouse Fulfillment Routing** — Assign each order line to one or more warehouses by region, priority, proximity, and available stock.
- **Multi-Warehouse Inventory** — Track and adjust stock across multiple warehouses with allocation, fulfillment, transfers, damage write-offs, recounts, and returns to saleable stock.
- **Online Design Studio** — Customers personalise products in a storefront canvas editor using text, uploaded images, clipart, and fonts across configured surfaces.
- **Print-Ready Fulfillment Files** — Each order's design is locked into an immutable snapshot and rendered into print-ready artwork for production, with bulk re-rendering for any that were missed.
- **Product Dependencies & Gating** — Block purchase of a product until the buyer owns a required prerequisite via a paid purchase, active license, or current cart.
- **Recycle Bin & Restore** — Deleted fields and groups move to a recycle bin where they can be restored, or permanently removed when no longer needed.
- **Saved Designs & Cart Drafts** — Customers save their own designs and carry a validated seven-day draft from the editor into the cart.
- **Stock Reservation** — Hold stock temporarily from add-to-cart through checkout so items are not oversold while a customer is buying.
- **Storefront Field Display** — Show selected custom fields to shoppers, grouped and display-formatted, with per-group and per-field storefront visibility control.
- **Validated Field Entry** — Entered values are coerced and checked against each field's type and rules, with the definition's default applied when no value is set.

## 3D Product Configurator

- **3D Model & Texture Assets** — Upload and manage alternate 3D model files and texture images and bind them to a product's configuration options.
- **3D Product Viewer** — Show a product as an interactive 3D model with set camera, lighting, environment, shadows, auto-rotate, and augmented-reality viewing.
- **Live 3D Product Configurator** — Shoppers pick configuration options and the 3D model updates in real time — colors, materials, surface finish, swapped parts, and shown/hidden parts.

## Cart & Checkout

- **Agent-Channel Checkout (UCP)** — An external agent can open and cancel a verified checkout session from supplied line items and buyer data.
- **Booking Checkout** — Booking-product cart lines become confirmed booking records when the order is placed.
- **Cart Recommendations & Recently Viewed** — An empty cart shows labelled recommendation sections — recently viewed, related, on-sale, trending, and featured fallbacks.
- **Checkout** — A checkout session captures addresses, shipping, and payment, recalculates totals, verifies order-readiness, and converts the cart into an order under lock.
- **Checkout & Order Placement** — Shoppers move from cart to a placed order with re-priced totals, stock allocation under lock, and automatic retry or cleanup of unpaid attempts.
- **Gift Card & Wallet Payment** — Gift-card and wallet tenders are held against the checkout and offset the amount due, and payment providers are filtered to those valid for the destination, currency, and amount.
- **Gift Card & Wallet Payment** — Gift-card and store-credit balances are held against the amount due and settle the order without a gateway charge when they cover the total.
- **Guest Checkout** — Customers can check out without an account using temporary shipping and billing addresses stored on the session.
- **Guest Checkout** — Buyers can complete a purchase without an account, optionally create one during checkout, and still view their own order confirmation.
- **Payment Method Selection** — Only payment providers valid for the buyer's country, currency, and amount are offered, and the chosen one is saved to the checkout.
- **Session & User Carts** — Anonymous carts merge into the customer's account on login, with duplicate carts healed and lines repriced when the operating currency changes.
- **Shipping at Checkout** — Customers enter a delivery address and pick from available shipping methods with rule-adjusted rates and delivery estimates.
- **Shipping Calculation** — Eligible shipping methods are listed for the cart and destination, with rule- and promotion-adjusted costs and estimated delivery dates.
- **Shopping Cart** — Customers can add, update, and remove any product type — including bundles, configurables, bookings, gift cards, and subscriptions — and emptying or editing lines releases the held stock.
- **Tax & Order Totals** — The order shows a jurisdiction-based tax breakdown and a correct running total for the billing destination.
- **Tax Calculation** — Tax is computed per line and on shipping by destination geography and priority, with compound rates and one-click regional presets like EU VAT.
- **Voucher Application** — Customers can apply and remove discount codes, with currency, per-customer limits, combination, sale-item, and minimum-order rules enforced.
- **Voucher Redemption** — Applied discount codes are re-validated against usage caps and per-customer limits at order creation, with usage counted atomically.
- **Wishlists** — Customers keep multiple named wishlists with priority, notes, and availability alerts, share public ones via URL, and move items into the cart.

## Payments

- **3DS / Strong Customer Authentication** — Complete 3DS/SCA customer-action flows and transition the payment to its final state.
- **Abandoned Order Cleanup** — Automatically cancel unpaid abandoned orders once the provider confirms closure and release held stock and tender authorizations.
- **Hosted & Integrated Checkout** — Build a provider-neutral checkout, start payments on the chosen provider, and report SDK load failures to the merchant.
- **Pay with Wallet at Checkout** — Customers can apply their wallet balance during checkout, with holds reserving funds until the order is paid and releasing them if the checkout is abandoned.
- **Payment Analytics** — View date-filtered payment performance with per-provider metrics, revenue over time, and status and method breakdowns.
- **Payment Providers** — Connect provider accounts, verify credentials, and offer eligible providers at checkout by shipping country.
- **Per-Country Payment Methods** — Sync available payment methods per country from the provider and selectively enable or disable them.
- **Refunds to Wallet** — Captured order and wallet payments can be returned to the customer's wallet as store credit, and mistaken credits can be reversed.
- **Staff Wallet Management** — Payments-authorized staff can search customer wallets, view ledgers, apply manual balance corrections, and freeze wallets to block all activity.
- **Store Credit Wallet** — Each customer gets a per-currency store credit balance they can view and spend, with a full history of their own transactions.
- **Transaction Lifecycle** — Settle, reconcile, refund, void, cancel, and record failures for payments with a full charge audit trail.
- **Wallet Ledger & Reconciliation** — Every wallet change is recorded in an append-only ledger that is reconciled against stored balances to detect and report drift.
- **Webhook Verification** — Ingest provider events with cryptographic signature verification, idempotent de-duplication, and retry of failed events.

## Orders & Returns

- **Multi-Currency Orders** — Each order stores base-currency equivalents of its monetary fields at a locked exchange rate alongside the customer's currency.
- **Order Lifecycle & Management** — Staff place, edit, re-status, cancel, and set payment state on orders through their full lifecycle, with unpaid cancellations automatically reversed.
- **Order Stock & Fulfillment** — Stock is reserved for open orders, deducted on shipment, and released or re-reserved as orders are cancelled, refunded, or reopened.
- **Product Sales Tracking** — Paid order quantities increment per-product sales counts for bestseller ranking, excluding bundle components and test orders.
- **Quick Reorder** — Customers rebuild a cart from a past order, with each item re-checked for current availability, stock, and backorder status.
- **Refund Workflow** — Full or partial refunds are calculated, allocated across captured tenders, executed, settled with the provider, or recorded when paid out by hand.
- **Returns & RMA** — Customers request returns on delivered orders and staff approve, reject, inspect, refund, and track the return shipment end to end.
- **Versioned Customer Addresses** — Customers save reusable shipping and billing addresses with a default per type; edits create new versions so past orders keep their original address.

## Shipping & Fulfillment

- **Carrier Accounts & Live Rates** — Connect carrier accounts to fetch live shipping rates and buy prepaid labels, with connection testing.
- **In-Store Pickup** — Offer pickup at physical locations with bookable time slots bound by operating hours and daily capacity.
- **Local Delivery** — Offer delivery only to addresses within a configured distance of a dispatch location.
- **Multi-Warehouse Fulfillment** — Ship from the correct warehouse per destination country using a priority-based fallback chain.
- **Rate Tables** — Charge tiered shipping prices selected by the cart's weight, subtotal, or quantity.
- **Return Labels** — Generate RMA return-label PDFs for return requests.
- **Shipment Tracking** — Track shipments via carrier polling and webhooks, keeping order status and tracking numbers in sync.
- **Shipping Documents** — Generate packing slips, commercial invoices, and CN22/CN23 customs forms for shipments.
- **Shipping Promotions** — Adjust shipping cost with free shipping, discounts, overrides, or surcharges applied by priority-ordered rules.
- **Shipping Zones** — Define geographic shipping zones by country, state, and postal-code pattern, and keep checkout payment-method filtering in sync with them.

## Point of Sale

- **Card Reader Integration** — Take card payments through an integrated reader, including capture and cancellation.
- **Card Reader Integration** — Stripe card readers pair to a terminal, show a branded splash screen, and report a tested connection status.
- **Checkout & Sales** — Cashiers browse the catalog, scan barcodes, build a cart, attach a customer, and complete a paid sale.
- **Customer-Facing Display** — Pair a secondary customer-facing screen to a terminal using single-use pairing codes.
- **Customer-Facing Display** — A secondary screen pairs to a terminal with a short-lived 6-digit code to show customers their transaction and promotions.
- **Digital Receipts** — Customers receive a POS receipt by email, SMS, or WhatsApp and can view it at a public receipt URL without an account.
- **End-of-Day Sales Reporting** — Generate a terminal's daily sales totals with payment-method breakdown and top products by revenue.
- **In-Store Inventory & Stock Control** — View per-warehouse stock levels and movement history, and record receive, damage, recount, and return adjustments.
- **Offline Mode** — Cache catalog, customers, and orders for offline use and replay queued offline sales once reconnected, deduplicated by local id.
- **Parked Carts** — Park a mid-transaction cart and restore it later to serve multiple customers at once.
- **Parked Carts** — Cashiers save an in-progress cart to serve another customer and restore it later, with stale parked carts expiring automatically.
- **Receipts & Order Lookup** — Look up POS orders, print thermal receipts, and send digital receipts by email, SMS, or WhatsApp.
- **Refunds & Voids** — Process full or partial refunds to the original method or gift card, and void current-shift cash sales while returning stock.
- **Shift & Cash Management** — Open and close cashier shifts with cash-in/out movements and expected-vs-actual drawer reconciliation.
- **Shift Management & Cash Reconciliation** — Cashiers open and close shifts with an opening float, log cash in/out, and reconcile counted versus expected cash at close.
- **Split-Tender Payments** — A single sale can be paid across cash, card, gift card, or multiple tenders.
- **Staff Discount Controls** — Staff apply vouchers and manual discounts within set limits, with manager-PIN override for over-limit amounts.
- **Staff Discount Controls** — Manual discounts are checked against per-cashier limits and require a manager PIN when they exceed those limits.
- **Staff Login & Terminal Unlock** — Staff authenticate and unlock a terminal via PIN, ID card, or WebAuthn biometrics, escalating to manager after repeated failures.
- **Terminal Lock & Staff Unlock** — Locked terminals are unlocked by PIN, swipe card, or biometric, with lockout on repeated failures and a full audit trail of lock events.
- **Terminal Management** — Pair a POS device to a terminal via pairing code, load its warehouse and config, and track heartbeats.

## Subscriptions & Recurring

- **Cancellation & Reactivation** — Cancel subscriptions immediately or at period end, expire them when the period lapses, and reactivate cancelled ones within the allowed window.
- **Dunning & Payment Recovery** — Retries failed charges with backoff, recovers payment during a grace period, cancels unrecoverable subscriptions, and emails customers about trials, renewals, and expiring cards.
- **Free Trials** — Start subscriptions on a trial period that converts to paid billing automatically when the trial ends.
- **Pause & Resume** — Pause an active or trial subscription with an optional auto-resume date, and resume it manually or automatically.
- **Plan Upgrades & Downgrades** — Customers switch plans with prorated charges or credits applied immediately, and pending scheduled changes can be cancelled before they take effect.
- **Recurring Billing** — Automatically prices and charges each subscription cycle, applying add-ons and discounts, and raises a paid order for every settled renewal.
- **Saved Payment Methods** — Captures and stores a reusable off-session payment token per customer, and lets it be updated or removed when not in use.

## Customer Analytics

- **Abandoned Cart Recovery** — Abandoned carts are captured, recovery emails are queued to selected shoppers, and recovered carts are marked.
- **Cohort Analysis** — Merchants group customers by first-purchase month, channel, and category and track retention and revenue over time.
- **Communication Preferences & Opt-Outs** — Customers control which marketing and app emails or SMS they receive, with transactional messages protected and a one-click unsubscribe-from-all, and every send is gated by those choices.
- **Customer Account Dashboard** — Shoppers see their own order history, spending trends, segment, loyalty status, and account metrics in one place.
- **Customer Accounts & Guest Checkout** — Shoppers buy as guests or registered customers, and guest records convert to full accounts and consolidate duplicates by email.
- **Customer Notes** — Staff record typed notes on a customer with optional follow-up dates and author tracking.
- **Customer Savings Tracker** — Shoppers see how much they have saved from vouchers, loyalty, and sales, plus savings they could still realize.
- **Customer Segmentation** — Customers are automatically classified into segments, with per-segment revenue and risk insights and a CSV export for staff.
- **Lifetime Value & Churn Prediction** — Merchants see each customer's historical and predicted lifetime value with a confidence tier and churn-risk score.
- **Opt-In & Engagement Insights** — Merchants see opt-in totals, rates, verification and trend reporting, plus a recommended contact frequency per customer based on order and engagement history.
- **Opt-In Verification** — Marketing email uses double opt-in confirmation and SMS numbers are verified by a time-limited code before promotional messages are allowed.
- **Personalized Product Recommendations** — Shoppers get product suggestions based on their purchase history, preferred categories, wishlist, and current sales.
- **Privacy & GDPR Compliance** — Merchants can irreversibly anonymise a customer, export a customer's preference and consent data, and keep an immutable audit trail with automatic log retention.

## Marketing & Growth

- **Achievement Badges** — Members automatically earn badges for behaviors like order counts, spend, reviews, and streaks, with optional point rewards.
- **Affiliate Payouts** — Approved commissions above a minimum threshold are batched into payouts that affiliates can request and staff process through PayPal or Airwallex, with full status tracking.
- **Affiliate Payouts** — Pay affiliate commissions through connected providers individually or in native batches, with fee and arrival estimates and cancellation of in-flight payouts.
- **Affiliate Programs** — Create and run multiple affiliate programs with percentage or fixed commissions, moving each between active, paused, and archived states.
- **Affiliate Signup & Approval** — Affiliates register and apply to programs, and staff approve, reject, suspend, or reactivate them with automatic notifications.
- **Attribution Review & Approval** — Pending referral attributions are validated against eligibility rules and approved, rejected, or auto-expired before rewards are released.
- **Automated Feed Sync** — Regenerate and deliver feeds on an hourly, daily, or weekly schedule, push updates to providers that support it, and clear out stale cached feed files.
- **Automatic & Bulk SEO Fill** — Fills missing meta titles and descriptions automatically on save or in bulk across chosen content types without overwriting existing values.
- **Automatic Enrollment** — New customers are enrolled as loyalty members at signup and granted the configured signup bonus.
- **Bulk Voucher Import & Export** — Merchants import, validate, preview, and export large voucher sets as CSV or XLSX with round-trip-safe columns and skip/overwrite/fail handling.
- **Commission Management** — Commissions are calculated on eligible orders, approved or rejected by staff, and automatically reversed on refund or cancellation, with the affiliate emailed at each step.
- **Double-Sided Rewards** — Referrer and referee rewards (store credit, coupons, or perks) are created, issued, redeemed, and expired, with status emails and automatic reversal on cancelled or refunded orders.
- **Feed Provider Accounts** — Connect multiple marketplace feed accounts per store with tested, encrypted credentials, a designated primary account, and enable/disable or delete controls.
- **Gift Cards** — Legacy voucher-backed gift cards report their remaining and original balance and deduct against purchases until spent.
- **Installable Feed Providers** — Install and update marketplace feed provider components from the Spwig update server.
- **Loyalty Campaigns** — Event-triggered, multi-step loyalty campaigns run targeted actions by segment and tier with cooldowns, step branching, and A/B holdout control groups.
- **Loyalty Points** — Members earn, hold, and lose points on an immutable ledger covering order and action earning, bonuses, admin adjustments, expiry, pending release, and reversals.
- **Loyalty Tiers** — Members are automatically promoted or demoted between tiers based on their spend, order count, and lifetime points.
- **Marketplace Feed Generation** — Convert your published catalog into standardized product feeds in XML, CSV, or JSON for Google Shopping, Facebook, and other marketplaces, with preview and download.
- **Member Segments** — Members are grouped into dynamic, rule-based segments from tier, points, order, spend, recency, and redemption criteria for targeting.
- **Monthly Affiliate Reports** — Each active affiliate receives a scheduled monthly report of their prior-month commissions, top orders, and pending balance.
- **Payout Provider Accounts** — Connect, test, and manage one or more payout-provider accounts with encrypted credentials and one default account per provider type.
- **Payout Provider Installation & Updates** — Install payout-provider packages from the component server and keep them updated to their latest version.
- **Payout Status Tracking** — Keep payout records current through signature-verified provider webhooks and scheduled status synchronization.
- **Program Performance Dashboard** — Date-bounded dashboard metrics cover the referral funnel, conversion rates, pending workload, risk, reward values, and top referrers, with old low-value events pruned on a retention schedule.
- **Redemption Limits & Usage Tracking** — Vouchers enforce total and per-customer usage caps atomically at order time, and release their usage when an unpaid order is cancelled.
- **Referral Fraud Detection** — Each referral is scored for risk from shared IPs, devices, velocity, and eligibility checks, and high-risk cases are re-reviewed and auto-rejected.
- **Referral Funnel Tracking** — Clicks, signups, and first orders from each referral link are recorded and rolled up into per-referrer counts.
- **Referral Links & Invitations** — Each customer gets a unique referral link they can share as a URL, QR code, or personalised invitation email.
- **Rewards & Redemption** — Members spend points on rewards and discounts, with the full redemption lifecycle handled: redeem, confirm, fulfill, cancel, expire, and refund.
- **SEO Content Generator** — Generates meta titles, meta descriptions, and keywords for a product, category, or other content object from its existing fields.
- **SEO Coverage Dashboard** — Shows site-wide SEO completeness, per-item status flags, and which objects are still missing metadata, with links to edit them.
- **SEO Provider Setup** — Connect, test, install, and update SEO generation providers with encrypted credentials, falling back to a built-in provider.
- **Share Rewards & Member History** — Loyalty members earn social-share badges for sharing and can view their own share totals, platform breakdown, and recent share history.
- **Share Tracking & Counts** — Every share by guests and logged-in customers is recorded and rolled up into public per-platform and total share counts shown on content.
- **Social Share Buttons** — Shoppers get share buttons on products, categories, blog posts, and pages, with the merchant controlling which platforms, placement, and appearance.
- **Social Sharing Analytics** — Staff see share totals, trends, platform breakdowns, top content and top sharers, with filterable share event and count reports.
- **Tracking Links & Attribution** — Affiliates generate unique tracking links, and clicks are recorded with a program-scoped cookie to attribute completed orders back to the referring affiliate.
- **Voucher Application at Checkout** — Shoppers apply and remove discount codes on their cart, with the discount validated and recorded against the order.
- **Voucher Campaign Attribution** — When a redeemed voucher is tied to a campaign, the order credits that campaign as a revenue touch-point.
- **Voucher Restrictions & Eligibility** — Merchants control who can redeem a code and when, using validity windows plus advanced rules like user group, email domain, country, payment method, and day/time.
- **Vouchers & Coupons** — Merchants create percentage, fixed-value, or gift-card discount codes with per-code discount rules and a single issued currency.

## Email & Communications

- **AI Email Template Translation** — Translate email templates into target languages using AI translation jobs that write results back to the template.
- **Delivery & Engagement Tracking** — Track opens, clicks, bounces, and complaints via tracking pixel, click redirects, UTM link tagging, and verified provider webhooks.
- **Delivery Status & Sandbox Testing** — Record delivery status on sent messages and route non-whitelisted recipients to a logged, non-sending path in sandbox mode.
- **DNS & Email Authentication** — Get recommended SPF/DMARC records, validate MX/SPF/DKIM/DMARC across resolvers, and DKIM-sign outbound mail for authenticated delivery.
- **Email Queue & Delivery** — Queue, send, retry, release held, and schedule outbound emails with stuck-message recovery and marketing send throttling.
- **Email Template Editing & Versioning** — Customize, clone, and version transactional and marketing email templates, with rendered MJML output and revert to prior versions.
- **Opt-Out & Message Privacy** — Skip sends to customers who have disabled that message type and redact sign-in/verification codes when viewing sent messages.
- **Sending Accounts & Routing** — Route mail to the right sending account by transactional or marketing purpose, test account connectivity, and prevent removal of the last transactional sender.
- **SMS & WhatsApp Messaging** — Send transactional SMS and pre-approved WhatsApp template messages to customers, with variable substitution and a default account per channel.
- **SMS Provider Setup & Management** — Install SMS/WhatsApp provider components, store encrypted credentials, test the connection, and keep providers updated.

## Blog & Content

- **Announcement Links** — Point an announcement at a product, category, blog post, page, or custom URL as a clickable destination.
- **Announcement Pop-ups** — Open a selected announcement as a modal with banner or background imagery, body text, and a call-to-action link.
- **Blog Discovery & Search** — Readers can browse, paginate, text-search, and filter published posts by category, tag, and featured selection.
- **Email Subscribers** — Readers subscribe with double opt-in and receive immediate, weekly, or monthly new-post emails filtered by category, with self-service preference and unsubscribe management.
- **Post Authoring & Publishing** — Staff can create, edit, permanently delete, publish, and revert posts to draft, while public readers see only published content.
- **Reader Engagement Metrics** — Each post records a session-deduplicated view count and shows an estimated reading time.
- **RSS Feed** — A configurable RSS feed publishes recent posts as full content or excerpts with author and taxonomy metadata.
- **Scheduled Announcements** — Set an optional expiry date so an announcement stops showing automatically once it passes.
- **Scheduled Publishing** — A post can be assigned a validated future publication time and is published automatically when due.
- **Social Auto-Sharing** — Connected social accounts auto-publish each new post with campaign-tagged links, and shares are token-refreshed and retried on failure.
- **Store Announcement Bar** — Show active announcements in the storefront header notification zone, with rotation and shopper dismissal that persists for the session.
- **Translated Announcements** — Display an announcement's title, body, and link text in the visitor's language when a translation exists.

## Design & Storefront

- **Brand Customization** — Change colors, typography, spacing, and other design tokens without code and see them compiled into the live storefront stylesheet with a preview.
- **Conditional Logic** — Rules change field requiredness, visibility, forced values, and step skipping based on what a visitor enters.
- **Dark Mode** — Themes can declare dark-mode tokens and get matching CSS generated for the prefers-color-scheme setting.
- **Design Token Cascade** — Override design values at the brand, theme, and component levels with a defined priority order, editable from either the brand builder or the theme side.
- **Drag-and-Drop Form Builder** — Staff build and reorder forms with typed fields, multi-step sections, and one-click duplication, then render them to the storefront.
- **Header & Footer Builder** — Assemble header and footer zones from preset layouts and widgets, with a live preview of each widget before publishing.
- **Navigation Menus** — Build header and footer navigation that shows or hides items per visitor based on device and session visibility rules.
- **Page Security Tiers** — Govern which components and customizations are allowed on a page by validating component type, tier, and placement permissions.
- **Page Templates & Components** — Render pages from versioned, registered component templates with instance and page context merged for display.
- **Response Management & Export** — Staff export completed responses to CSV and recover or purge deleted forms from a recycle bin.
- **Spam Protection** — Honeypot and reCAPTCHA checks silently drop or reject spam submissions before they are stored.
- **Submission Actions & Notifications** — Each submission can trigger staff notification emails, templated auto-replies, and signed webhooks to external systems.
- **Submission Capture & Validation** — Visitors submit forms with server-side validated fields, safe file uploads, and saved drafts for partial completion.
- **Theme Developer Toolkit** — Developers get a tokenized dev workspace that syncs theme files from an SDK or ZIP, compiles token CSS, and validates the theme before release.
- **Theme System** — Browse, install, and keep storefront themes up to date from the update-server catalogue, with bundled header/footer presets applied on install.
- **Widget Types** — Place and preview storefront widgets such as logo, search, mini cart, account menu, and language/currency selectors.

## Page Builder

- **Custom Element Builder** — Compose reusable page elements from primitives in a tree editor, using column-layout presets to arrange child containers.
- **Draft, Publish & Version History** — Edit in draft, publish a single live version, preview any saved snapshot, and revert the page to an earlier version.
- **Live Model Data Binding** — Map element content fields to a model's fields so elements display real record data, including computed values, media thumbnails, prices, and dates.
- **Live Preview with Real Records** — Preview and render a custom element against a selected real record before publishing it to the storefront.
- **Multilingual Pages** — Translate page and element content into multiple languages, immediately or via scheduled background jobs, falling back to base language when no exact translation exists.
- **Page & Element Templates** — Start a page from a stored template and reuse existing pages or elements by cloning their full structure.
- **Per-Page Settings & SEO** — Set a page's SEO, theme, header/footer, design, authentication, cache, and translation options, plus a captured preview thumbnail.
- **Reusable Element Library** — Save, browse, search, and filter a library of custom elements by name, target model, and active status.
- **Visibility & Targeting Rules** — Show or hide elements per visitor using geo, language, currency, time, and schedule rules, with per-visitor content rendered only when its rule chain passes.
- **Visual Page Editor** — Build and arrange pages from nestable elements, then save, reorder, duplicate, or delete them with the page draft kept in sync.

## Media Library

- **Media Library** — Upload, organise into folders, tag, bulk-edit, and track where each image or video is used across the store.
- **Media Translation** — Asset text fields such as alt text and captions can be translated into multiple languages and marked as verified.
- **Recycle Bin & Asset Recovery** — Deleted assets go to a recycle bin where they can be restored or permanently purged, so nothing is lost by accident.
- **Responsive Image Optimization** — Images are converted to AVIF/WebP with multiple thumbnail sizes and served as responsive picture sources sized to each device.
- **Video Hosting & Streaming** — Uploaded videos are transcoded to WebM/MP4, served with seek support and a poster frame for product and content pages.

## Search & Discovery

- **Document Search** — Index and search the text inside uploaded PDF, Word, Excel, and plain-text files.
- **Search Analytics** — See trending and zero-result queries, click-through rates, and dashboard stats, with CSV export.
- **Search Autocomplete** — Shows predictive matches as the shopper types, grouped by products, categories, brands, and blog posts.
- **Search Redirects** — Route specific search terms to a chosen URL using exact, contains, prefix, or regex rules.
- **Site Search** — Customers search products, categories, brands, and blog posts with type, price, and stock filters, sorting, pagination, and localized results.
- **Typo Tolerance & Synonyms** — Near-miss and misspelled queries still return results via spelling correction, fuzzy matching, and synonym expansion.

## Internationalization

- **AI Content Translation** — Translate product, page, and email content into your active languages using AI, on demand or in bulk, with a coverage view showing what's left.
- **Exchange Rate Providers** — Connect external rate providers, test their credentials, pick a primary, and auto-sync rates with a priority fallback chain.
- **Geo Business Rules** — Runs merchant-defined rules that set currency, show a banner, or redirect based on a visitor's country, region, device type, or VPN status.
- **GeoIP Detection** — Detects a visitor's country, region, and city from their IP and auto-sets their currency and language, with provider configuration, live testing, accuracy correction, and a manual visitor override.
- **Locked Order Exchange Rates** — Record the exact rate, currency pair, and source used at order placement for an auditable historical trail.
- **Manual Rate Overrides** — Set your own fixed rates per currency pair that take precedence over providers, and lock them so auto-sync won't overwrite them.
- **Multi-Currency Conversion** — Convert amounts between currencies with a configurable markup and target-currency rounding, resolved through cache, manual, and provider rates.
- **Storefront Languages** — Turn storefront languages on or off and set the default; activating a language automatically queues translation of UI strings.
- **Storefront UI String Translation** — Translate and override every storefront interface string per language, import translation packs, and lock specific keys from auto-translation.
- **Translation Editor & Field Locking** — Edit source and translated field values per language and lock individual fields so automatic translation won't overwrite manual wording.
- **Translation Providers** — Connect external machine-translation provider accounts with stored credentials and test the connection before use.
- **Visitor & Traffic Analytics** — Records page views and reports traffic trends, top and landing pages, UTM campaign attribution, and referrers over a chosen date range, with automatic data retention.

## Agentic Commerce

- **Agent Identity & Spend Controls** — Each calling agent is identified and authenticated, with per-agent spend caps, allowed tenders, and rate limits you can verify or block.
- **Agent-Facing Catalog & Discovery** — AI shopping agents can discover your store and browse, search, and view products in a standard format.
- **Agentic Checkout & Orders** — AI agents can build a cart, set address and shipping, pay, and place an order, with a signed record of what was authorized.
- **Agentic Commerce Controls & Readiness** — Turn agent commerce on or off per protocol, use an emergency kill switch, and see a single readiness verdict for the store.
- **Merchant Signing Keys** — The store manages the cryptographic keys that sign agent transactions and mandates, with rotation, retirement, and a published public key set.
- **Tamper-Evident Agent Audit Log** — Every agent action is written to an append-only, hash-chained log that cannot be altered or deleted.

## Enterprise & Security

- **Admin Access Control** — Decide which staff can reach the admin, what sections they see by permission category, and whether they are limited to read-only.
- **Permission Coverage Audit** — Flags admin-managed areas that no role permission category covers so no part of the backend is left ungoverned.
- **POS Staff Permissions** — Control which staff can use POS terminals and merge their effective permission limits across roles for the register at login.
- **Single Sign-On (SSO) Login** — Staff sign in to and out of the admin using your company's existing OIDC identity provider.
- **SSO Connection Security** — SSO client secrets are encrypted at rest and provider connections are restricted to validated HTTPS endpoints to prevent SSRF and DNS-rebinding.
- **Staff Provisioning & Role Mapping** — Staff accounts are created on first sign-in and granted staff or admin access based on their identity-provider group membership, and non-staff logins are blocked.
- **Staff Roles & Team Management** — Create roles from eight presets or by cloning, assign and remove staff members, and have each role's permissions apply automatically.

## Platform & Administration

- **Admin API Access Tokens** — Create, authenticate, and revoke bearer tokens for admin-API access with per-token expiry, IP allowlisting, and least-privilege scoping.
- **Advanced Product Type Import** — Imports complex WooCommerce product types — bundles, composites, add-ons, gift cards, bookings, and subscriptions — resolving cross-product references after the first pass.
- **Automatic Retries & Endpoint Health** — Failed deliveries retry with exponential backoff, repeatedly failing endpoints are auto-disabled, and you can reset and re-enable them from a health view.
- **Component Marketplace** — Browse the update server's catalog of themes, widgets, and provider components with search and filters, then install any item and view its version history.
- **Component Marketplace** — Merchants can browse, filter, and search themes, widgets, and provider components with full details before installing.
- **Component Reviews & Ratings** — Merchants read ratings and reviews from other stores and submit their own rating and feedback on installed components.
- **Component Updates & Rollback** — Keep installed themes, widgets, and provider components current with checksum-verified downloads, dependency checks, post-install health status, and one-click rollback to a prior version.
- **Content & Link Rewriting** — After import, downloads embedded images and finds old-site links so they can be reviewed and repointed at the new store.
- **Cookie Consent Management** — Visitor cookie choices across necessary, analytics, marketing, and functional categories are recorded as a GDPR Article 7(1) consent audit trail.
- **Custom Domain Setup** — Point your own domain at the store, with DNS resolution validated and the web server configured and reloaded to serve it.
- **Delivery Logs & Monitoring** — Browse and inspect every delivery attempt with payload, status, response, and timing, see 24-hour endpoint stats, and have old records auto-pruned.
- **Error & Bug Reporting** — Python and browser errors are captured, deduplicated, and batched to the Spwig update server, and staff can submit detailed bug reports from a guided wizard.
- **Hotfixes & Patches** — See which numbered platform hotfixes are missing, apply them, and roll them back if needed.
- **Import Rollback & Recovery** — Cancel, retry, or fully undo an import — down to individual failed items — and recover jobs left running by a dead worker.
- **In-App Help Center** — Customers and staff get semantic search over published help topics, contextual suggestions by page, popularity ranking, and a helpful/not-helpful feedback loop.
- **Language Packs** — Install a ready-made language pack that adds locale files, UI string overrides, help content, and translated email templates for a new site language.
- **License & Installation Registration** — Register the installation with the update server and keep its license current through signature-verified refreshes.
- **Licensing & Installation Integrity** — Software license acceptance is recorded and auditable, installation dates are tamper-checked, and platform credentials are kept refreshed against the licence server.
- **Live Sales Activity Feed** — Sales, refunds, and developer-signup events are appended to an append-only activity feed with amount, currency, product, and identity detail.
- **Managed Custom Domains (Hosted)** — On Spwig-hosted plans, staff can add, verify, inspect, and remove a custom domain through the hosting control server.
- **One-Click Component Install** — Merchants install free or licensed components directly into their store at a chosen version.
- **Outgoing Webhooks** — Register endpoints that receive JSON events when orders, products, stock, customers, shipments, subscriptions, or payments change.
- **Paid Components & Licensing** — Merchants purchase premium components and have their installation's entitlements recognized for install access.
- **Platform Upgrades** — Upgrade the store platform to a new release on a chosen channel via a managed blue-green process, with live progress, release notes, cancellation, and rollback.
- **Signed & Secured Delivery** — Each event is HMAC-signed with a per-endpoint secret and delivered only to validated HTTPS targets, so receivers can verify authenticity and internal addresses are blocked.
- **Spwig-to-Spwig Migration & Sync** — Migrate or synchronize a full store between two Spwig instances with a diff preview before changes and batched media transfer.
- **SSL & HTTPS** — Serve the store over HTTPS using a free Let's Encrypt certificate, your own uploaded certificate, an externally managed certificate, or a self-signed one.
- **SSL Monitoring & Auto-Renewal** — Certificate expiry, validity, and renewal status are tracked, and eligible Let's Encrypt certificates renew automatically before they lapse.
- **Store Import Wizard** — Import a catalog, customers, and orders from WooCommerce, Shopify, Magento, or CSV with pre-flight checks, field mapping, and image transfer.
- **Testing & Sandbox Mode** — Send a live test event to check an endpoint is reachable, and run in sandbox mode where external deliveries are recorded but not dispatched.
- **Trash & Restore** — Deleted records are soft-deleted and hidden from normal views instead of being removed, and can be restored intact later.
- **Two-Factor Authentication & Trusted Devices** — Staff sign-ins are protected by a second factor, with the option to trust a browser or mobile device so it can skip 2FA until the trust expires or is revoked.
