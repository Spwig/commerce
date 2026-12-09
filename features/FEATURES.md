# Spwig Features

> 280 features · 20 categories. Every entry is derived from real, code-verified capabilities. Auto-generated from the Spwig source code.

## Categories

- [Product Catalog](#product-catalog) (18)
- [3D Product Configurator](#3d-product-configurator) (2)
- [Cart & Checkout](#cart-checkout) (17)
- [Payments](#payments) (13)
- [Orders & Returns](#orders-returns) (8)
- [Shipping & Fulfillment](#shipping-fulfillment) (10)
- [Point of Sale](#point-of-sale) (24)
- [Subscriptions & Recurring](#subscriptions-recurring) (7)
- [Customer Analytics](#customer-analytics) (13)
- [Marketing & Growth](#marketing-growth) (42)
- [Email & Communications](#email-communications) (12)
- [Blog & Content](#blog-content) (12)
- [Design & Storefront](#design-storefront) (16)
- [Page Builder](#page-builder) (10)
- [Media Library](#media-library) (5)
- [Search & Discovery](#search-discovery) (6)
- [Internationalization](#internationalization) (17)
- [Agentic Commerce](#agentic-commerce) (8)
- [Enterprise & Security](#enterprise-security) (7)
- [Platform & Administration](#platform-administration) (33)

## Product Catalog

- **Back-in-Stock Alerts** — Customers subscribe to out-of-stock items and are notified once when the item is restocked.
- **Booking Products** — Sell appointments, classes, rentals, and events with availability checks, slot reservations, rescheduling, cancellations, status transitions, and waitlists.
- **Custom Designs in Cart & Checkout** — A validated design draft carries its calculated price into the cart and expires automatically if it is not purchased.
- **Custom Fields** — Define and organize extra data fields, grouped per record type, on products, categories, orders, and customer profiles.
- **Custom Product Setup** — Staff configure which products are customizable, their print surfaces, editor options, starting templates, and design-fee rates.
- **Design Fee Pricing** — Per-design fees are calculated automatically from the surfaces used, uploaded images, clipart, and text objects.
- **Digital Downloads** — Deliver purchased digital files through time-limited signed download links.
- **Gift Cards** — Sell, redeem, and refund funded gift cards with balance lookups and checkout tender.
- **License Key Management** — Issue license keys, manage device activations against a limit, fire license webhooks, and sync licenses with external providers.
- **Multi-Warehouse Inventory** — Track and move stock across warehouses with allocation, fulfillment, transfers, damage write-offs, and physical recounts.
- **Print-Ready Fulfillment Files** — On order, each custom design is locked to an immutable snapshot and composited into print-ready files for production.
- **Product Dependencies** — Require that a customer already owns or is buying a prerequisite product before a dependent product can be purchased.
- **Product Design Editor** — Customers personalize products in a canvas editor using text, uploaded images, clipart, and fonts across multiple surfaces.
- **Recycle Bin & Restore** — Deleted fields and groups move to a recycle bin where they can be restored, or permanently removed when no longer needed.
- **Saved Designs** — Signed-in customers save, reload, update, and delete their own product designs with per-surface thumbnails.
- **Stock Reservation** — Temporary cart-level stock holds prevent overselling between add-to-cart and checkout.
- **Storefront Field Display** — Show selected custom fields to shoppers, grouped and display-formatted, with per-group and per-field storefront visibility control.
- **Validated Field Entry** — Entered values are coerced and checked against each field's type and rules, with the definition's default applied when no value is set.

## 3D Product Configurator

- **3D Product Viewer** — Shoppers see a product as an interactive 3D model with the merchant's chosen camera angle, lighting, background, exposure, auto-rotate, and augmented-reality view.
- **Live 3D Configurator** — As a shopper picks configuration options, the 3D model updates to show the chosen base colors, material finish, textures, swapped parts, and shown or hidden components.

## Cart & Checkout

- **Booking Checkout** — Converts booking cart items into confirmed booking records against the order when the order is placed.
- **Cart Recommendations** — An empty or active cart shows labelled, deduplicated recommendation sections including recently viewed, related, on-sale, trending, and featured products.
- **Checkout & Order Placement** — Customers enter shipping and billing addresses, choose shipping and payment, and a validated cart is converted into an order with final totals.
- **Checkout & Order Placement** — Turns a validated cart into a placed order, capturing shipping and billing addresses, checking readiness, and re-pricing the total at placement before committing the order.
- **Gift Card & Split-Tender Payment** — Gift card and wallet balances are applied against the order total so only the remaining amount is charged to the payment provider.
- **Gift Card & Store Credit Payment** — Buyers can pay with gift-card balance or wallet credit as held tenders, combine them with a gateway charge for the remainder, and have fully-covered orders settle without a card charge.
- **Guest & Account Checkout** — Buyers can check out as a guest or create an account during checkout, and guests can still view their own order confirmation afterward.
- **Payment Method Selection** — Shows payment providers available for the buyer's resolved country and currency and records the selected provider for the checkout.
- **Session & User Carts** — Shoppers build a cart as a guest or logged-in user, with items, quantities, and currency kept consistent and anonymous carts merged into the account on login.
- **Shipping & Pickup Selection** — Shows the shipping methods and in-store pickup options available for the destination with rule-adjusted rates and delivery estimates, and records the buyer's choice.
- **Shipping Calculation** — The cart returns the shipping methods available for the destination with rule-adjusted costs and estimated delivery dates, ready to select at checkout.
- **Subscription Checkout** — Creates recurring subscriptions from subscription cart lines when the order is placed, linked to the originating order.
- **Tax & Order Totals** — Calculates the order subtotal, voucher discount, shipping cost, and address-based jurisdictional tax into a final total stored on the cart.
- **Tax Calculation** — Carts compute destination-based tax per line and on shipping, with one-click regional presets like EU VAT.
- **Voucher & Discount Codes** — Applies discount vouchers to the cart and re-validates each one with usage tracking when the order is placed, aborting the order if any voucher is no longer valid.
- **Voucher Application** — Customers apply or remove discount codes at checkout, with currency, usage-limit, combination, sale-item, and minimum-order rules enforced.
- **Wishlists** — Customers keep multiple named wishlists with notes and priority, share them via public link, and move saved items into the cart.

## Payments

- **3DS / Strong Customer Authentication** — Collect the 3DS/SCA second factor and transition the payment once the customer completes the required action.
- **Customer Store Credit Wallet** — Each customer gets a single-currency wallet they can top up, view, and track transaction-by-transaction.
- **Hosted & Integrated Checkout** — Build a provider-neutral checkout, create a payment for the amount due, confirm it, and mark the order paid.
- **Immutable Wallet Ledger & Reconciliation** — Every wallet entry is immutable and each balance is reconciled against its ledger sum to detect and report drift.
- **Pay with Wallet at Checkout** — Customers spend their wallet balance at checkout, with holds reserving funds during the session and settling when the order is paid.
- **Payment Analytics** — Report date-filtered transaction, provider, revenue, payment-method, webhook, and refund metrics with previous-period comparison.
- **Payment Providers** — Connect provider accounts, test credentials, set a default, and offer eligible providers at checkout by shipping country.
- **Payment Reconciliation & Recovery** — Poll providers to reconcile diverging payment states, record failures for later retry, cancel stale intents, and alert admins to SDK load failures.
- **Per-Country Payment Methods** — Sync available payment methods per country from the provider and enable or disable each one globally or by country.
- **Refund to Store Credit** — Refunds can be returned to the customer's wallet as a distinct, reversible credit kept separate from other balance top-ups.
- **Transaction Lifecycle** — Settle charges and run full or partial refunds, cancellations, and pre-capture voids with linked records.
- **Wallet Administration** — Staff can search and inspect customer wallets, apply manual balance corrections, and freeze a wallet to block money movement.
- **Webhook Verification** — Ingest provider webhooks with signature verification and idempotent processing, and retry events that failed.

## Orders & Returns

- **Multi-Currency Orders** — Orders and refunds store base-currency equivalents computed from the order's locked exchange rate for consistent reporting.
- **One-Click Reorder** — Customers rebuild a cart from a past order, with each product and variant re-checked for existence and available or backorderable stock.
- **Order & Sales Insights** — Summarize a customer's order count, base-currency spend, average order value, and status mix, and keep per-product sales counts current from paid orders.
- **Order Lifecycle** — Staff move orders through validated statuses with tracking numbers and audit notes, and cancel eligible orders within the customer window while releasing reserved stock.
- **Order Notes** — Attach internal or customer-visible notes to an order, attributed to the authoring user.
- **Refund Workflow** — Issue refunds that are planned across the original payment tenders (gift card/wallet before gateway), executed once per order under lock, and recorded in base currency.
- **Returns (RMA)** — Customers request returns on delivered orders, and staff approve or reject them, inspect received items with condition grades and restocking fees, and track return shipments from label to warehouse receipt.
- **Versioned Addresses** — Customers keep reusable shipping and billing addresses with a single default per type; edits create new versions so past orders still reference the address they shipped to.

## Shipping & Fulfillment

- **In-Store Pickup** — Offer pickup at active locations with 30-minute slots bounded by operating hours, capacity, and preparation time.
- **Live Carrier Rates & Labels** — Fetch live rates from connected carrier accounts and buy shipping labels with tracking numbers and recorded carrier cost.
- **Local Delivery** — Determine whether a delivery address falls within a location's configured radius using great-circle distance.
- **Multi-Warehouse Fulfillment** — Pick the ship-from warehouse per destination country using a primary source with priority-ordered fallbacks.
- **Rate Tables** — Charge tiered shipping prices from lookup tables based on cart weight, subtotal, or item count.
- **Return Labels** — Produce an RMA return-label PDF listing returned items and return instructions for the customer.
- **Shipment Tracking** — Keep shipment and order tracking in sync and advance order status as carrier webhooks and polling report milestones through to delivery.
- **Shipping Documents** — Generate packing slips plus commercial invoices and CN22/CN23 customs forms for international shipments as PDFs.
- **Shipping Rules & Discounts** — Adjust shipping cost with prioritized rules that apply free shipping, discounts, overrides, or surcharges per cart, address, method, and customer.
- **Shipping Zones** — Match destinations to geographic zones by country, state, and postal-code pattern, keeping checkout payment options in sync.

## Point of Sale

- **Card Reader Integration** — Connect Stripe Terminal readers and push correctly sized branded splash screens generated from the store logo to each reader type.
- **Card Reader Payments** — Take card-present payments through a connected Stripe Terminal reader, including capture and cancellation.
- **Checkout & Payment Tenders** — Complete a POS sale with cash, card, gift card, or multiple tenders split across one sale, with change and over-tender handling.
- **Checkout & Split-Tender Payments** — Ring up items by catalog browse or barcode scan, apply vouchers and gift cards, and take payment across cash, card, and gift card in one sale.
- **Customer Management at the Till** — Search customers with order and loyalty history, or create a walk-in customer during a sale.
- **Customer-Facing Display** — Pair a secondary screen to a terminal using a time-limited single-use 6-digit code to show customers the transaction.
- **Digital & Public Receipts** — Send receipts by email, SMS, or WhatsApp and give customers a tokenized public receipt page they can view without logging in.
- **Loyalty at the Till** — Preview points earned for an amount and award loyalty points to the member on a completed sale.
- **Offline Mode & Sync** — Keep selling and adjusting stock while offline, then sync queued sales and adjustments back idempotently on reconnect.
- **Order Lookup & Digital Receipts** — Look up POS orders and receipt data and send receipts by email, SMS, or WhatsApp.
- **Parked Carts** — Save an in-progress cart and restore it later to serve another customer.
- **Parked Carts** — Save a mid-transaction cart and restore it later to serve another customer, with automatic expiry of abandoned parked carts.
- **Refunds & Voids** — Process full or partial refunds and void orders, reversing payments and updating shift totals.
- **Refunds & Voids** — Issue full or partial refunds against POS or web orders and void same-shift sales, reversing shift totals and provider charges.
- **Sales Reporting** — Aggregate a terminal's daily sales and refund totals, transaction count, average transaction value, and per-payment-method breakdown.
- **Shift & Cash Management** — Open and close shifts on a terminal and record cash-in and cash-out movements against the open shift.
- **Shift Management & Cash Reconciliation** — Open and close cashier shifts with opening float, cash in/out movements, and expected-vs-counted cash reconciliation.
- **Staff Discount Controls** — Cashiers apply item or cart discounts within their limit, and over-limit discounts require a manager PIN approval.
- **Staff Discount Controls** — Apply staff discounts within per-user limits and require a manager PIN to authorize discounts that exceed those limits.
- **Store Inventory & Stock Adjustments** — View terminal and cross-location stock levels and record receive, damage, recount, and return adjustments with an audit trail.
- **Terminal Management** — Pair a device to a POS terminal and load its warehouse and configuration, with heartbeat tracking.
- **Terminal Management & Pairing** — Register and pair tablets or registers to a store, then auto-discover and sync their connected card readers.
- **Terminal Unlock & Biometric Security** — Staff sign in and unlock terminals by PIN, swipe card, or biometric, with manager-only unlock after repeated failures.
- **Terminal Unlock & Security** — Unlock terminals by PIN, staff card, or biometrics, with manager escalation and lockout after three failed attempts.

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
- **Affiliate Payouts** — Pay affiliates individually or in batches through the right provider account, with cancellation of unclaimed or unfunded payouts.
- **Affiliate Programs** — Create and run multiple affiliate programs with percentage or fixed commissions, moving each between active, paused, and archived states.
- **Affiliate Signup & Approval** — Affiliates register and apply to programs, and staff approve, reject, suspend, or reactivate them with automatic notifications.
- **Attribution Review & Approval** — Pending referral attributions are validated against eligibility rules and approved, rejected, or auto-expired before rewards are released.
- **Automated Feed Sync** — Regenerate and deliver feeds on an hourly, daily, or weekly schedule, push updates to providers that support it, and clear out stale cached feed files.
- **Automatic & Bulk SEO Fill** — Fills missing meta titles and descriptions automatically on save or in bulk across chosen content types without overwriting existing values.
- **Automatic Enrollment** — New customers are enrolled as loyalty members at signup and granted the configured signup bonus.
- **Bulk Voucher Management** — Generate up to 1,000 codes at once and activate, deactivate, or clone vouchers in bulk from the admin.
- **Commission Management** — Commissions are calculated on eligible orders, approved or rejected by staff, and automatically reversed on refund or cancellation, with the affiliate emailed at each step.
- **Customer Share Activity** — A signed-in customer can view their own total shares, per-platform breakdown, and most recent share events.
- **Double-Sided Rewards** — Referrer and referee rewards (store credit, coupons, or perks) are created, issued, redeemed, and expired, with status emails and automatic reversal on cancelled or refunded orders.
- **Feed Provider Accounts** — Connect multiple marketplace feed accounts per store with tested, encrypted credentials, a designated primary account, and enable/disable or delete controls.
- **Gift Card Balance & Redemption** — Look up a gift card's remaining and original balance and redeem against it until the balance reaches zero.
- **Installable Feed Providers** — Install and update marketplace feed provider components from the Spwig update server.
- **Installable Payout Providers** — Install and update payout-provider integrations as packaged components from the Spwig update server.
- **Loyalty Campaigns** — Event-triggered, multi-step loyalty campaigns run targeted actions by segment and tier with cooldowns, step branching, and A/B holdout control groups.
- **Loyalty Points** — Members earn, hold, and lose points on an immutable ledger covering order and action earning, bonuses, admin adjustments, expiry, pending release, and reversals.
- **Loyalty Tiers** — Members are automatically promoted or demoted between tiers based on their spend, order count, and lifetime points.
- **Marketplace Feed Generation** — Convert your published catalog into standardized product feeds in XML, CSV, or JSON for Google Shopping, Facebook, and other marketplaces, with preview and download.
- **Member Segments** — Members are grouped into dynamic, rule-based segments from tier, points, order, spend, recency, and redemption criteria for targeting.
- **Monthly Affiliate Reports** — Each active affiliate receives a scheduled monthly report of their prior-month commissions, top orders, and pending balance.
- **Payout Provider Accounts** — Connect, test, enable, and remove multiple payout-provider accounts with encrypted credentials and one default account per provider type.
- **Payout Status Tracking** — Track each payout to a terminal state via signature-verified provider webhooks and scheduled status syncs.
- **Program Performance Dashboard** — Date-bounded dashboard metrics cover the referral funnel, conversion rates, pending workload, risk, reward values, and top referrers, with old low-value events pruned on a retention schedule.
- **Referral Fraud Detection** — Each referral is scored for risk from shared IPs, devices, velocity, and eligibility checks, and high-risk cases are re-reviewed and auto-rejected.
- **Referral Funnel Tracking** — Clicks, signups, and first orders from each referral link are recorded and rolled up into per-referrer counts.
- **Referral Links & Invitations** — Each customer gets a unique referral link they can share as a URL, QR code, or personalised invitation email.
- **Rewards & Redemption** — Members spend points on rewards and discounts, with the full redemption lifecycle handled: redeem, confirm, fulfill, cancel, expire, and refund.
- **SEO Content Generator** — Generates meta titles, meta descriptions, and keywords for a product, category, or other content object from its existing fields.
- **SEO Coverage Dashboard** — Shows site-wide SEO completeness, per-item status flags, and which objects are still missing metadata, with links to edit them.
- **SEO Provider Setup** — Connect, test, install, and update SEO generation providers with encrypted credentials, falling back to a built-in provider.
- **Share Tracking & Counts** — Every share by a logged-in or guest shopper is validated and recorded, with per-platform totals maintained and exposed publicly on the storefront.
- **Share-to-Earn Rewards** — Loyalty members automatically earn achievement badges when they share, via the social_share badge criteria.
- **Sharing Analytics** — Staff get a dashboard of share totals, trends, platform distribution, top content and sharers, with filterable share-count and share-event reports.
- **Social Share Buttons** — Shoppers can share products, categories, blog posts, and pages to social platforms or email from configurable, placement-controlled buttons shown only where the merchant enables them.
- **Tracking Links & Attribution** — Affiliates generate unique tracking links, and clicks are recorded with a program-scoped cookie to attribute completed orders back to the referring affiliate.
- **Voucher Application at Checkout** — Customers apply an eligible voucher to their cart and see the discount calculated and recorded on the order.
- **Voucher Import & Export** — Import and export vouchers as CSV or XLSX for round-trip bulk editing with validation on upload.
- **Voucher Usage Reporting** — View total uses, distinct customers, discount totals, remaining capacity, and recent redemptions per voucher.
- **Vouchers & Coupons** — Create percentage, fixed-value, or gift-card discount codes with validity windows, usage limits, and advanced restrictions.

## Email & Communications

- **AI Email Template Translation** — Translate email templates into target languages using AI translation jobs that write results back to the template.
- **Delivery & Engagement Tracking** — Track opens, clicks, bounces, and complaints via tracking pixel, click redirects, UTM link tagging, and verified provider webhooks.
- **DNS & Email Authentication** — Get recommended SPF/DMARC records, validate MX/SPF/DKIM/DMARC across resolvers, and DKIM-sign outbound mail for authenticated delivery.
- **Email Queue & Delivery** — Queue, send, retry, release held, and schedule outbound emails with stuck-message recovery and marketing send throttling.
- **Email Template Editing & Versioning** — Customize, clone, and version transactional and marketing email templates, with rendered MJML output and revert to prior versions.
- **Message Outbox & Delivery Log** — Review recent messages in a searchable staff outbox filtered by text, status, and type, with per-message delivery states.
- **Messaging Preferences & Sandbox** — Honor each customer's communication preferences and restrict sends to a whitelist while testing in sandbox mode.
- **Provider Components & Updates** — Install SMS and WhatsApp provider components from the update server and upgrade them when newer versions are available.
- **Sending Accounts & Routing** — Route mail to the right sending account by transactional or marketing purpose, test account connectivity, and prevent removal of the last transactional sender.
- **SMS & WhatsApp Provider Accounts** — Connect gateway accounts with encrypted credentials, test connectivity, and set one default provider per channel.
- **SMS Messaging** — Send SMS to customers using reusable templates with variable substitution, tracked from send to sent or failed.
- **WhatsApp Messaging** — Send pre-approved WhatsApp template messages with parameters through a connected WhatsApp provider.

## Blog & Content

- **Announcement Links** — Link an announcement to a product, category, blog post, page, or custom URL as a clickable destination.
- **Announcement Management & Scheduling** — Staff create, edit, search, prioritize, enable, and set expiry on announcements, and can attach visibility-rule groups.
- **Announcement Pop-ups** — Open a modal announcement with full body content and an image shown as a banner or an overlaid background.
- **Blog Discovery & Search** — Readers can browse, paginate, text-search, and filter published posts by category, tag, and featured selection.
- **Email Subscribers** — Readers subscribe with double opt-in and receive immediate, weekly, or monthly new-post emails filtered by category, with self-service preference and unsubscribe management.
- **Multilingual Announcements** — Serve per-language translations of announcement title, body, and link text based on the visitor's language.
- **Post Authoring & Publishing** — Staff can create, edit, permanently delete, publish, and revert posts to draft, while public readers see only published content.
- **Reader Engagement Metrics** — Each post records a session-deduplicated view count and shows an estimated reading time.
- **RSS Feed** — A configurable RSS feed publishes recent posts as full content or excerpts with author and taxonomy metadata.
- **Scheduled Publishing** — A post can be assigned a validated future publication time and is published automatically when due.
- **Social Auto-Sharing** — Connected social accounts auto-publish each new post with campaign-tagged links, and shares are token-refreshed and retried on failure.
- **Store Announcements** — Show enabled announcements in the storefront, ordered by priority, with scroll/cycle/fade rotation and per-session dismissal.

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

- **AI Content Translation** — Automatically translates product, page, and email content into your active languages using AI translation jobs.
- **Automatic Rate Updates** — Rates refresh on a schedule from active providers in priority order, with sync status recorded and stale cached rates cleaned up.
- **Currency Conversion** — Convert amounts using a resolved rate with optional percentage markup and per-currency rounding, falling back through manual, provider, and cached rates.
- **Exchange Rate Providers** — Connect one or more live exchange-rate feeds, test their credentials, pick a primary, and enable, disable, or remove them.
- **Geo Business Rules** — Trigger storefront actions such as setting currency, showing a banner, or redirecting based on visitor country, region, device, or VPN status.
- **GeoIP Detection & Auto-Localization** — Detects each visitor's country, region, and city from their IP and automatically sets their currency and language, with manual override and visitor-reported corrections.
- **GeoIP Provider Management** — Configure, test, prioritize, and enable or disable multiple geolocation providers from a staff admin console.
- **Language Management** — Activate, deactivate, reorder, and set the default site language.
- **Locked Order Exchange Rates** — Each order stores an immutable snapshot of the rate used and its source, so historical orders always reflect the rate applied at purchase.
- **Manual Exchange Rates** — Set, edit, bulk-import, activate, or delete your own currency-pair rates, including locking chosen rates against provider overwrites.
- **Per-Country Configuration** — Maintain per-country defaults — default and accepted currencies, default and supported languages, and EU membership — that drive localization.
- **Rate Provider Add-ons** — Install new exchange-rate provider components from the marketplace and update them to the latest version.
- **Storefront Text Overrides** — Customize and translate any storefront UI string per language, with downloadable import/export packs and render-time resolution.
- **Translation Coverage Reporting** — See aggregate and per-language translation coverage across content, email templates, and storefront UI strings.
- **Translation Providers** — Connect, test, and enable external translation provider accounts with encrypted credentials.
- **Translation Queue & Progress** — Monitor translation job progress and retry, cancel, or estimate the size of a translate-all run.
- **Visitor & Traffic Analytics** — Staff dashboard of visitor traffic with KPIs, bounce rate, trends, and top/landing pages, including campaign attribution, bot and device classification, daily rollups, and data retention.

## Agentic Commerce

- **Agent Activity Audit Trail** — Records every agent action in a tamper-evident, append-only log the merchant can verify.
- **Agent Checkout & Orders** — AI agents can create, update, complete, cancel, and retrieve checkouts, with signed order mandates attached to paid orders.
- **Agent Commerce Enablement** — Turn AI-agent shopping on or off for the store, with a kill switch and a live readiness verdict covering payment, shipping, and key setup.
- **Agent Discovery & Protocol Endpoints** — Publishes the store's discovery document, capability set, and public keys so AI agents can find the store and its protocol endpoints.
- **Agent Identity & Trust** — Identifies calling agents by signed request, promotes trusted agents to verified, and blocks or unblocks agents by hand.
- **Agent Spending & Permission Controls** — Set per-agent limits on spend, payment tender, allowed goods, and request rate.
- **Agent-Visible Catalog** — Lets AI agents search, look up, and receive a push feed of the store's sellable products in a standard shape.
- **Signing Key Management** — Generates, pre-publishes, rotates, and retires the store's signing keys so agent trust stays valid across rotations.

## Enterprise & Security

- **Admin Access Control** — Decide which staff can reach the admin, what sections they see by permission category, and whether they are limited to read-only.
- **Permission Coverage Audit** — Flags admin-managed areas that no role permission category covers so no part of the backend is left ungoverned.
- **POS Staff Permissions** — Control which staff can use POS terminals and merge their effective permission limits across roles for the register at login.
- **Single Sign-On (SSO) Login** — Staff sign in to and out of the admin using your company's existing OIDC identity provider.
- **SSO Connection Security** — SSO client secrets are encrypted at rest and provider connections are restricted to validated HTTPS endpoints to prevent SSRF and DNS-rebinding.
- **Staff Provisioning & Role Mapping** — Staff accounts are created on first sign-in and granted staff or admin access based on their identity-provider group membership, and non-staff logins are blocked.
- **Staff Roles & Team Management** — Create roles from eight presets or by cloning, assign and remove staff members, and have each role's permissions apply automatically.

## Platform & Administration

- **Advanced Product Type Import** — Imports complex WooCommerce product types — bundles, composites, add-ons, gift cards, bookings, and subscriptions — resolving cross-product references after the first pass.
- **API Access & Tokens** — Issue scoped, expiring API tokens for integrations and track each token's usage.
- **Automatic HTTPS & SSL** — Get a free Let's Encrypt certificate that is installed and auto-renewed so the store serves over HTTPS.
- **Automatic Retries & Endpoint Health** — Failed deliveries retry with exponential backoff, repeatedly failing endpoints are auto-disabled, and you can reset and re-enable them from a health view.
- **Bring Your Own Certificate** — Upload your own PEM certificate and key, or use an externally managed certificate, instead of auto-issued SSL.
- **Component Installation** — Merchants install free or licensed components directly from the marketplace at a chosen version.
- **Component Marketplace** — Browse the component catalog and install themes, utilities, providers, and language packs with checksum verification.
- **Component Marketplace Browsing** — Merchants can browse, filter by type, and inspect marketplace components with their local install status shown.
- **Component Ratings & Reviews** — Merchants read component reviews and post their own store-attributed 1–5 star ratings.
- **Component Updates & Rollback** — Check installed components for updates, update and health-check them after install, and roll back or remove a version.
- **Consent & License Audit Records** — Keep GDPR cookie-consent and software-license acceptance audit trails with versioning.
- **Content & Link Rewriting** — After import, downloads embedded images and finds old-site links so they can be reviewed and repointed at the new store.
- **Custom Domain Setup** — Point your own domain at the store, with DNS checks and automatic web-server configuration.
- **Delivery Logs & Monitoring** — Browse and inspect every delivery attempt with payload, status, response, and timing, see 24-hour endpoint stats, and have old records auto-pruned.
- **Error Reporting & Telemetry** — Capture and batch-send deduplicated error reports, bug reports, and opt-out anonymous usage telemetry to the update server.
- **Help Center & Contextual Help** — Searchable multilingual help topics with vector and keyword search, in-page suggestions, view tracking, and feedback.
- **Hotfix Management** — Apply numbered platform hotfixes between full releases and roll them back when needed.
- **Import Rollback & Recovery** — Cancel, retry, or fully undo an import — down to individual failed items — and recover jobs left running by a dead worker.
- **Language Pack Installation** — Install language packs that add locale files, UI string overrides, help content, and email template translations.
- **Licensing & Activation** — Self-register the installation to obtain credentials and keep signed licenses and service secrets refreshed.
- **Managed Domains for Hosted Stores** — On Spwig-hosted plans, attach, verify, and remove a custom domain through the hosting control server.
- **Outgoing Webhooks** — Register endpoints that receive JSON events when orders, products, stock, customers, shipments, subscriptions, or payments change.
- **Paid Component Purchasing & Entitlements** — Merchants see which paid components their license covers and get a purchase link to buy and install the rest.
- **Platform Integrity & Licensing** — Detect installation tampering via a signed fingerprint and keep platform license secrets refreshed.
- **Platform Updates** — Upgrade the platform to a new release with staged download, prechecks, and blue-green cutover that can roll back.
- **Sales Activity Feed** — Log sale, refund, and developer-signup events with amount, currency, and product to an HQ event feed.
- **Signed & Secured Delivery** — Each event is HMAC-signed with a per-endpoint secret and delivered only to validated HTTPS targets, so receivers can verify authenticity and internal addresses are blocked.
- **Soft Delete & Recovery** — Deleted records are hidden but recoverable, with restore and an explicit permanent-delete option.
- **Spwig-to-Spwig Migration & Sync** — Migrate or synchronize a full store between two Spwig instances with a diff preview before changes and batched media transfer.
- **SSL Monitoring** — See the current domain, SSL mode, certificate expiry, validity, and whether renewal is due.
- **Store Import Wizard** — Import a catalog, customers, and orders from WooCommerce, Shopify, Magento, or CSV with pre-flight checks, field mapping, and image transfer.
- **Testing & Sandbox Mode** — Send a live test event to check an endpoint is reachable, and run in sandbox mode where external deliveries are recorded but not dispatched.
- **Trusted Devices for 2FA** — Let staff mark a device as trusted to skip 2FA for a set period, with revoke and auto-expiry.
