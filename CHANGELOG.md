# Changelog

All notable changes to the Spwig eCommerce Platform will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.9.2] - 2026-12-20

A security release, plus fixes for tills, subscriptions, loyalty points and carrier rates. It also
makes product pages faster for stores with a separate storefront and lets you change a payment
account's keys, and it upgrades Django and the sign-in library.

**Read "Before and after you upgrade" below first.** Several fixes need a setting or a command
from you, and stores behind Cloudflare must set one variable.

### Before and after you upgrade

**Before you upgrade**

- **Tills: don't clear their browser data.** From 1.7.3 to 1.9.1, offline till sales that included
  tax or a voucher were refused when the till uploaded them. After 10 tries the till gave up and
  kept them on the device, so no order, stock movement, shift total or payment was recorded.
  1.9.2 prices offline sales the way the online till does, and the updated till app sends the kept
  sales again by itself. That only works if the till's browser data is still there. Update every
  till, let it reconnect, and check that your sales for that period are complete.
- **Stores behind Cloudflare: set `SPWIG_BEHIND_CLOUDFLARE=true`.** Spwig now ignores visitor-address
  headers it can't trust. Without the setting, every visitor looks like one address and shares one set
  of rate limits. Behind another proxy or load balancer, set `SPWIG_TRUSTED_PROXY_NETWORKS` to its
  addresses. Installs with no proxy need no change. Installs made with our installer get the matching
  web server rules.
- **Stores that talk to servers on their own network.** Spwig now refuses to connect to private
  addresses from webhooks, store migrations, backups, licence servers, translation services and mail
  relays. If you need one, set the matching variable: `SPWIG_COMPONENT_ALLOW_PRIVATE_HOSTS=1` (for
  provider components such as a licence server, translation API or a mail relay on the same machine),
  `SPWIG_MIGRATION_ALLOW_PRIVATE_HOSTS=1` (only while migrating from a shop on your own network) or
  `SPWIG_BACKUP_ALLOW_PRIVATE_HOSTS=1` (remote backup targets).
- **Installed from source with the shipped `docker-compose.yml`?** Read the secret-key section in
  UPGRADING.md. Your store was running on a secret key published in the repository, so anyone could
  forge download links and email confirmations, and anyone who saw the database or a backup could read
  saved provider passwords. From 1.9.2 the store makes its own keys on first start, keeps them in a new
  `secrets` volume and moves its saved data to them. Everyone signs in again once, and links sent
  before the upgrade stop working. A new key can't take back what was readable before: make new API keys
  at your payment, payout and shipping providers and a new SSO client secret, run
  `manage.py agentic_rotate_keys --overlap-days 0` if agentic commerce was on, and delete or lock away
  database dumps and backups made before 1.9.2, including remote copies. After restoring such a backup,
  keep the store's current key and run `manage.py rotate_secret_key --from-published --resign`.
  Installer, bundle and hosted stores are not affected.
- **Stores using their own web server or a bundle install.** Add the new rules for the `/media/`
  folder (below), or take `default.conf` and `docker-compose.yml` from the 1.9.2 bundle.

**After you upgrade**

Run these from your Spwig folder with `docker compose exec shop python manage.py <command>`:

- `find_suspect_guest_accounts` (read-only). Lists accounts that look like checkout guests but were
  taken over or can sign in, and takeovers that already finished. Review the list.
- `list_trials_charged_twice`. Lists customers whose trial plan was charged at checkout and again
  when the trial ended, so you can refund them.
- `expiry_backlog`, then `expiry_backlog --apply`. Loyalty points and referral credit now expire as
  your rules say, but only from this upgrade on. The command shows what would expire first.
- `sanitize_stored_media`, then `sanitize_stored_media --apply`. Shows media saved by earlier
  versions that isn't safe (web pages saved as posters, SVGs kept as uploaded, file types the media
  library no longer takes). `--apply` cleans the SVGs and moves the other files to a quarantine
  folder; their entries go to the recycle bin. Files listed as "check by hand" are outside the media
  library.
- `sanitize_stored_rich_text`. Reports formatted text saved before 1.9.2 (product descriptions, blog
  posts, text elements, form labels) that cleaning would change. At start it only reports and writes
  nothing. Pages Spwig shows clean this text as they show it, and text is cleaned when it is next
  saved, but the storefront API returns stored text as it is: **a separate storefront keeps showing
  the older text until you run `sanitize_stored_rich_text --apply`.** That rewrites it after saving
  the original values to a file only the store can read, in the private data folder (the path is
  printed, with a warning if that folder isn't on its own volume: then copy the file somewhere
  safe). `sanitize_stored_rich_text --restore <file>` puts them back. YouTube, Vimeo and VideoPress
  players are kept, but the scripts some editors added to resize them are removed: if your separate
  storefront doesn't limit frame widths, give video frames `max-width: 100%` and
  `aspect-ratio: 16 / 9` first, or they can be wider than a phone screen.
- `sync_ui_string_registry`. Registers the new storefront texts.
- `review_subscription_offers` and the **Needs review** filter in Subscriptions. Review held
  subscriptions, fix the plan or product, then set them active again. Subscriptions moved to a plan
  that isn't sold with their product are held at their next renewal; approve legitimate ones as
  grandfathered.
- `find_gift_card_value_vouchers`. Lists "Gift Card Value" vouchers (see below).
- `find_unmatchable_voucher_restrictions`. Lists vouchers whose payment-method rule can't match.
- `check_review_images`. Lists reviews with images that aren't store media; `--apply` sends those
  reviews back to pending.
- `recount_license_activations`. Run once so licence keys show the right number of devices.
- Affiliates: `allocate_payout_commissions` (a dry run), then `--apply`. Restart your Celery workers
  after upgrading.
- If you use Entra single sign-on, turn on **My identity provider only issues verified email
  addresses** (single-tenant, no guests), or make Entra send the verified-email claim. Until then
  staff can't sign in with it. `/admin/login/?password=1` still works.
- **Custom scripts.** Custom page scripts and custom-code widgets can now be added only by the owner,
  and any that load libraries from jsdelivr, cdnjs or unpkg are blocked by the store's content
  security policy. Review yours, and host the files in the media library instead.
- **Payment providers.** **Reconfigure Credentials** used to add a second account. If you have used it,
  open **Settings > Payment Providers** and switch off the account you no longer need. Don't delete
  it: you need it to refund the orders paid with it.
- **Media rules for the web server.** Installs made with our installer get them at the next start (the
  old file is kept as `default.conf.before-spwig-media-rules`, nginx checks the result, and the change
  is undone if it rejects it). Otherwise run `ensure_media_rules --print-snippet`, paste it inside
  `location /media/`, reload the web server, and set `SPWIG_MEDIA_RULES_ADDED=true`. Stores whose
  `/media/` goes through a proxy such as MinIO need the rules added by hand; the dashboard says so.
- **Component signing key.** The private key used to sign components moves out of the public media
  folder and is replaced at the next start. If your store ever signed or verified a component, treat the
  old key as exposed, and send the new public key to anyone who had the old one.
- **Customer SMS verification is off by default.** It never worked before 1.9.2 (no code was sent).
  Turn it on in SMS settings if you want it.
- **AI shopping.** Existing capped assistants are now refused digital products (including gift cards)
  until you allow them, and caps must be in the store's currency. Stores that allow unverified
  checkout should tick **Allow digital goods by default** if they sell digital goods that way.
- Files uploaded before 1.9.2 are not cleaned again except by the commands above.

### Security

Fixes are grouped by area, most serious first.

**Accounts and sign-in**

- **Checkout guests can't be taken over.** Anyone could register or convert an account under a
  `guest_` or walk-in name and receive the orders, vouchers and receipts meant for a customer. These
  names are reserved, accounts with a password never receive guest orders, and guests convert only
  through the emailed link.
- **Single sign-on needs a verified email.** A first sign-in can no longer take over an account whose
  address was never confirmed, and each identity links once. SSO now uses PKCE, and the owner gets a
  **Linked Sign-ins** list to see and remove links.
- **A password change ends every sign-in.** Storefront tokens, Merchant app and till sign-ins and
  trusted devices all end. Disabling password sign-in or anonymising an account does the same.
- **Storefront tokens no longer work on staff APIs,** and a staff member's storefront token acts as a
  customer only.
- **Sign-in attempts are limited per account.** Wrong passwords are counted per account: 10 a
  minute and 60 an hour from one address, and 300 an hour from all addresses. Signing in correctly never
  counts.
- **The till asks for the second factor too.** Till sessions from before the upgrade end, and a Merchant
  app sign-in can't be renewed through the till, nor the other way round.
- **Manager and cashier PINs can't be guessed at speed:** 10 checks a minute and 30 wrong PINs or
  unknown cards an hour per till account.
- **Customer SMS codes** verify only the number they were sent to, and texts go only to the verified
  number.

**Payments and money**

- **Prices and vouchers are checked when the order is placed,** not only when added to the cart. Gift
  cards, store credit and vouchers are charged before an order counts as paid, and a voucher's rules
  hold from applying it to placing the order.
- **Subscriptions and memberships are granted only after a payment is on record,** and a charge whose
  outcome is unknown is confirmed or handed to staff, never repeated blindly.
- **Affiliate payouts can't be paid twice,** and tracking links lead only to the store or partner sites
  you list. The anonymous conversion postback endpoint is gone.
- **AI shopping limits are enforced at checkout,** each signed request can be used once, and a store-wide
  daily cap is available.
- **Licence keys** can't be activated on more devices than allowed, the public licence API no longer
  shows device details, and activations are rate limited.
- **Spreadsheet exports can't carry formulas.** A cell that starts like a formula gets an apostrophe in
  front.

**Till**

- **Card readers.** A reader payment pays for one sale on the till it was raised for, and is
  confirmed before the sale is paid.
- **Customer displays** pair only with their own till, wrong pairing codes pause pairing, and a
  signed-out or disabled till closes its display at once.
- Gift card sales and balance checks need till permissions, and the till spends only what online
  checkouts haven't reserved.

**Email**

- **Email links go only where the email pointed.** Click tracking no longer redirects to made-up
  addresses, and links to other sites are counted only in campaigns.
- **Confirming or unsubscribing takes a button click,** so mail scanners can't do it. Nothing is sent
  to addresses that bounced, complained or are on the do-not-mail list.
- **Only the owner changes email templates that carry sign-in links, invitations or keys,** how
  transactional email and verification texts are sent, and the store's web addresses. Other staff can't
  readdress or refill a scheduled email. Customer text can't break out of an email template.
- **Staff can't read licence keys, reset links or confirmation tokens.** Only the owner reads the text of
  sensitive emails and whole licence keys. Other staff see the last four characters of a key.
- **Blog subscriptions can't be used to mail-bomb an address.** One confirmation email per address per 10
  minutes, and 5 attempts a minute per visitor.

**Storefront content**

- **Formatted text staff write keeps only its formatting.** Scripts in product descriptions, blog
  posts, text elements, form labels and announcements are removed together with their contents, and
  text is escaped wherever scripts build markup. YouTube, Vimeo and VideoPress players are kept in a
  sandbox and keep a 16:9 shape on store pages.
- **Page builder writes need the CSRF token and a JSON body.** Before, another site could change a
  published page while a merchant was signed in.
- Search redirects and marketplace links lead only to http(s) addresses or store pages.
- Hidden page elements stay hidden everywhere except in the page builder opened by staff.

**Uploads and media**

- **Uploads are checked by content everywhere.** SVGs are rebuilt by one sanitiser, and HTML and XML
  uploads are refused. Broken images and images over 40 million pixels (16 million for customers) are
  refused, and customer design uploads are rate limited.
- **The web server serves media safely.** Scripts and pages under `/media/` download, and SVGs are
  sandboxed.
- **The component signing key moves out of public media** (see above). Developer submissions are kept
  privately.
- **Backups keep private uploads,** and encrypted ones keep the signing keys.

**Admin permissions**

- Staff views now check what the staff member may do, not only that they are staff. Subscription
  actions, outbox emails, SMS accounts, store web addresses and similar settings are owner-only or need
  the matching permission.
- **Installs from source no longer run on a published secret key.** The store makes its own secret key
  and email encryption key on first start. SSO client secrets saved in plain text are encrypted.

**Outbound requests**

- **Webhooks, store migrations, AI-assistant key lookups, translation and GeoIP test buttons,
  licence providers, backups and provider components can't reach internal addresses,** including cloud
  metadata and carrier-grade NAT. Each connection is pinned to the address that was checked, and
  redirects aren't followed. The webhook test button shows status and timing only.

**Rate limits and visitor address**

- **The visitor's address is the one they can't choose.** Audit logs, allowlists and rate limits no
  longer trust headers a visitor can send. The store's own port answers only on the server itself in
  installs from source, and the development setup no longer opens the database and Redis to the network.
- Address search has per-visitor and per-store limits (429 with Retry-After), so visitors can't use up
  the store's quota. The licence API is limited to 30 requests a minute per address for activation.
- Sign-in, PIN and SMS limits are described above.

**Libraries**

- **Django 5.2.20**, with the fixes Django released since 5.2.17.
- **django-allauth 65.23.1** (from 0.63.6), the library behind sign-in, social login and 2FA. What it
  changes for staff and customers is under "Changes in behaviour and API". It adds one database
  migration (`mfa.0003`), applied when you upgrade. The unused `dj-rest-auth` package is removed.
- fido2 2.3.0, msal 1.40.0 and google-api-python-client 2.204.1. The Stripe library stays at 11.6.0,
  and Spwig now fixes the Stripe API version it talks to (`2025-02-24.acacia`, the version it already
  used), so a later library update can't change Stripe's answers without a matching code change.

**Reporting a security issue**

- Reports now go to **support@spwig.com** (the old security address bounced). There is no bug bounty,
  and we reply to new findings only. See `SECURITY.md`. Each store's `/.well-known/security.txt` names
  the same address and links to that policy.

### Fixed

- **Offline till sales with tax or a voucher** are recorded again (see above), and a difference is
  accepted and flagged for staff instead of the sale being refused.
- **Till manual discounts** are taken off the amount charged. Before 1.9.2 they were recorded but the
  customer paid the full price.
- **Subscription trials are no longer charged twice.** A trial plan was charged at checkout and again
  when the trial ended. `list_trials_charged_twice` finds the customers affected.
- **Carrier rates are never priced at 0.** A real-time rate that couldn't be read no longer shows as free
  shipping.
- **Loyalty points are earned only on paid orders,** on what was paid for the goods.
- **Points and credit expire.** Loyalty points expire per lot, only the unspent part, and referral credit
  expires the same way. Reminders follow the same rules. Expiry starts at this upgrade.
- **Subscription payments are handled carefully.** Retries and dunning cycles are fulfilled, a charge that
  went through is never marked failed or repeated, no "payment failed" email is sent for a charge that
  went through, upgrades and downgrades prorate correctly, and customers see a plain reason for a failed
  payment instead of the provider's text.
- **Checkout stops** when a product went off sale or the chosen shipping method no longer fits. Draft,
  discontinued and in-store-only products can't be bought online.
- **Gift cards** can't pay for a gift card, and orders paid in full by gift card charge it when placed.
- **Affiliate payouts reach PayPal and Airwallex,** which always failed before. Request payouts use the
  store currency instead of USD.
- **Reviews.** **Auto-approve reviews** works, and editing an approved review sends it back for approval.
  Cancelling a fixed-value loyalty redemption works and returns the credit.
- **Customers can withdraw a pending return** and can't change one already made.
- **SMS verification codes are sent** (none were before).
- **Single sign-on settings save,** and Merchant app SSO can complete.
- **Stores under a market or sub-path** (such as `/nz/` or `/shop/`) get admin access rules, hosted
  limits and maintenance mode like any other store. A cancelled hosted store's admin shows a clear
  page instead of looping.
- **Page builder dialogs work again,** and reverting or syncing a page keeps who may see each element.
- **Storefront messages from scripts** (cart, checkout, wishlist, search) use your translations
  instead of always English.
- **Products load much faster through the API.** Each view saved the product and searched the whole
  cache, twice. Views are now only counted, and none is lost if several people open a product at once.
  This concerns stores with a separate storefront.
- **Opening a product no longer sends a webhook.** Each view through the API was reported as
  **product.updated**.
- **Old visitor sessions are deleted** every day when they have expired, and a storefront's own
  server or a search engine no longer starts a new one on each product.
- **Reconfigure Credentials changes the account.** You can renew its keys, add a webhook secret or
  switch to live payments. Its orders, refunds and payment methods stay with it. Saved keys are not
  shown, and empty fields keep them.
- **Live keys are enough.** Connecting Stripe, Square or Airwallex for live payments no longer asks for
  test keys.
- **Webhook events Spwig doesn't need are no longer shown as failed.** Until now they also kept events
  about subscriptions that Stripe renews by itself from being handled.
- **Visitors don't wait for our location service.** Your store pauses for a while if the service
  refuses or doesn't answer.
- **The lists of products on sale and in clearance work** in the API. They always failed.
- **The till says when there have been too many attempts** instead of retrying and using up another.
- **Address suggestions are no longer kept by a CDN.** An error could be cached and shown to every
  customer.
- Licence key export, spreadsheet exports of customer totals, and the setup wizard's favicon work again.

### Changes in behaviour and API

- **Subscriptions can't be created through the API.** `POST /api/subscriptions/subscriptions/` always
  answers 403 `subscription_requires_checkout`. Subscriptions start through checkout. The SDK's
  `subscriptions.create()` and the React `useCreateSubscription` get this 403.
- **Blog subscription verify and unsubscribe are POST requests,** and the SDK's
  `blog.verifySubscription` must POST.
- **Storefront tokens are refused on `/api/admin/` and `/api/pos/`.** Use the Bearer app or till sign-in.
- **Gift Card Value vouchers are refused at checkout.** They bought gift cards and their balance was never
  reduced. Give holders a gift card for the balance.
- **Voucher payment-method rules** must name provider keys (`stripe`, `paypal_checkout`, ...). `card`,
  `apple_pay` and `bank_transfer` no longer match. A voucher's minimum order counts goods only.
- **Prices are re-checked at order time.** If a price changed since it was added to the cart, the
  customer is asked to review the cart. Cart responses can carry `voucher_notices`.
- **Owner-only settings:** credential email templates, how transactional email and verification texts are
  sent, outbox editing, store web addresses, SSO links.
- **Custom page scripts and custom-code widgets are owner-only** and load as files; CDN hosts (jsdelivr,
  cdnjs, unpkg) are blocked in custom code.
- **Media library file types:** jpg, png, gif, webp, avif, ico, svg, mp4, mov, webm, mkv, avi, glb, gltf
  and hdr, checked by content. BMP, TIFF, PDF and similar now answer 400 through the API.
- **Return requests:** customers get 405 on PUT, PATCH and DELETE, and can cancel with
  `POST /api/return-requests/{id}/cancel/`. `merchant_notes` is no longer returned.
- **Reviews** can't be moved to another product (400). Review images must be store media links.
- **Licence API:** device details are limited in size and shape (400), `license_info` includes
  `product_id`, public deactivations are capped per key per day (429), and licence webhooks are now
  delivered. Webhook and licence webhook URLs must be public HTTPS.
- **AI shopping:** `403 order_limit_exceeded`, `daily_limit_exceeded`, `digital_goods_not_allowed`,
  `limit_currency_mismatch`, `store_daily_limit_exceeded`, and `409 limit_busy`. Each checkout POST
  must be signed afresh (`401 signature already used`), a wrong Content-Digest is refused, and requests
  with a query string must sign `@query`. Retries must be re-signed.
- **Affiliates:** payouts are whole commissions, oldest first, and can't be edited afterwards. Mark as
  paid is removed (create a payout instead). Partner sites must be domain names.
- **`X-Script-Name` is no longer read.** Sub-path installs need `SUBPATH` (the installer sets it).
- **Secret key variable:** it is `SPWIG_SECRET_KEY`. Older docs named it differently.
- **Exports** quote text cells and neutralise formulas. The system upgrade and hotfix screens accept only
  real version numbers.
- **Migrations added** in several apps; going back to an earlier version needs a database restore once
  loyalty or wallet reversals exist. Restart your Celery workers after upgrading.
- **Sign-in (allauth 65):** turning 2FA on or off and managing recovery codes always ask for the
  password first; having just signed in no longer counts. That page also offers "Send me a sign-in
  code", for accounts without a password. The new-password page has a "Cancel" button. Verification
  emails for accounts the store creates itself (not through the sign-up form) are now sent; before,
  they never went out. A secondary address that isn't verified no longer blocks 2FA setup, but the
  primary address must be verified.

## [1.9.1] - 2026-12-08

A security release. We recommend that every store upgrades, especially stores
with more than one staff account or with customer accounts switched on.

**Check after upgrading.** Staff roles are now enforced on every admin screen and
action. If a staff member relied on a screen their role never covered, they will
now be refused. Give their role the matching category under Users & Roles. Store
owner accounts are not affected.

**Check before upgrading: your backup schedule.** The built-in backups did not work
before this release. If a schedule is switched on, it starts making real backups after
the upgrade. A full backup needs about as much disk space as your media files, for
every day you keep. See *Backups and restores* below.

**Check after upgrading: your stock.** Spwig now takes goods out of stock when you ship an
order. Until now they stayed in the **on hand** number, and allocated, for good. The upgrade
corrects this for your existing orders once: both numbers go down together, so you can sell at
least as many as before. The stock movements called "Shipped with earlier orders" show what was
changed. If you have counted or corrected the stock of a product since you shipped its orders,
its **on hand** number may be too low after the upgrade. Count those products again.

### Security

- **Customers can no longer reach the media library.** The media library's API
  accepted any signed-in customer, who could change or permanently delete the
  store's images. It is now for staff only: uploading needs full access to an area
  that uses images, and editing or deleting needs full access to Media.
- **Reward redemption lists need a staff login.** Three loyalty lists and one design
  list in the admin could be opened without signing in. The redemption list showed
  reward codes with customer names and email addresses.
- **Only staff can manage affiliate programs.** A signed-in customer could create an
  affiliate program with its own commission rate, and affiliates could change their
  own approval status and edit their payouts. Affiliates can still apply, update
  their own details, create links and request payouts.
- **Staff roles are enforced everywhere.** Many admin screens, background actions
  and API endpoints checked only that someone was a staff member, not what their
  role allows. Orders, shipping, payments, customers, catalog, gift cards, wallets
  and the rest now check the role: "View" to look, "Full" to change.
- **Staff can't make themselves the owner.** Any staff member could assign
  themselves a role, and someone managing staff accounts could make themselves a
  store owner or edit the owner's account. Assigning roles now needs full access to
  Users & Roles, and owner accounts can only be changed by an owner.
- **Sign-in emails and codes are hidden from staff.** The email outbox showed staff
  the links in password resets and invitations, which was enough to take over an
  account. Those messages, and codes in text messages, are no longer readable there.
- **What you paid for a product is private.** Everyone could read the **Cost** of a product
  through the storefront's product API, without signing in. This was so in every version up to
  1.9.0. If you fill in costs, your margins could be read. The API no longer returns
  `cost_amount`.
- **Reviews never show email addresses.** The API for product reviews returned the customer's
  user name. For customers who had ordered as a guest and then created an account, that is their
  email address. It now returns the name they chose, or for example "Jane D.". The store's own
  pages did the same for customers without a name.
- **The address of your warehouse is private.** The product API told everyone the street, phone
  number and position of every active warehouse. Now it does that only for places where customers
  can collect their order, and for shops. For others, it only says the city and the country.
- **Customers only see vouchers issued to them.** Any signed-in customer could list
  every active code through the API. They can still check a code they have.
- **Addresses on packing slips and invoices are only text.** A customer could make your server
  load pictures from other servers, or from its own disk, when one of these documents was
  created. This is fixed in 1.9.1. Customers also no longer see technical details if a document
  can't be created.
- **Database backups are kept out of the public media folder.** Visitors who knew or
  guessed a file's name could download it. The first start after upgrading moves
  existing backups to a private folder, or closes the old one if there is nowhere to
  move them. **If your store ever had files in `media/backups`, treat what is in them
  as exposed.** They hold your customers' details. Change the staff passwords and
  the payment, email and API keys your store used at the time.
- **Downloadable products are private from the first upload.** Some files were saved to
  the public media folder, where anyone with the address could open them, and the
  customer's own download link failed. Files already there are moved within about an
  hour of upgrading. Their old addresses were public.
- **Stores installed from the source code are closed to the network.** With our
  `docker-compose.yml`, anyone who could reach the server's ports could open the database,
  Redis and file storage with no or default passwords, download the files of digital
  products, and take over the store. These ports now answer only on the server itself.
  **If you installed with `git clone`:** get the new file and run `docker compose up -d`.
  If the server was reachable from the internet, change all passwords and keys. Stores set
  up with our installer were not affected.
- **App notifications follow staff roles.** New-order, stock and customer-message alerts
  in the Merchant app went to every staff member's phone. They now go only to staff
  whose role covers orders, the catalog or customers.
- **Order details need access to Orders.** Any staff account could open or cancel any
  order through the customer API, and the dashboard showed sales figures and customer
  messages to every staff member.
- **Bulk actions need "Full" access.** Actions on admin lists, such as marking orders
  paid or approving payouts, ran for anyone who could view the list.
- **API tokens are shown only to the person who created them** and to store owners.
- **POS access is checked on every request,** not only when signing in to the POS.
- **Owner-only tools are owner-only.** The database browser and query runner,
  backups and backup destinations, the file manager, system logs, data migration,
  store sync and the update server address now open only for store owner accounts.
- **One payment pays for one order.** A shopper with technical knowledge could reuse a
  payment for a second order with the same total. **Check after upgrading:** look for
  paid orders that share a payment ID with another order.
- **Guests can only pay for their own checkout.** A visitor could start a payment for
  someone else's checkout and then open that order's confirmation page.
- **An order contains only what was paid for.** A customer could cover their cart with a
  gift card, then add a bundle or a much larger gift card, and get it without paying for
  it. **Check after upgrading:** look for paid orders whose items add up to more than their
  subtotal, above all orders with gift cards in them.
- **Subscriptions and paid memberships start when they are paid.** A customer with technical
  knowledge could place the order without paying and have an active membership. With bank
  transfer or cash, they now start when you mark the order as paid. **Check after upgrading:**
  filter your active subscriptions by *First order: Never paid*. Not all of them are wrong: a
  bank transfer may have arrived without the order being marked as paid. A refund does not end
  a subscription, so cancel it as well.
- **Licence keys wait for the payment.** Products set to create the key with the order sent
  key and download before an online payment had gone through. **Check after upgrading:**
  look for keys that belong to unpaid or cancelled orders.
- **A new account doesn't come with someone else's orders.** In stores that offer an
  account before or during checkout, anyone who typed the email address of an earlier
  guest and chose a password got that guest's orders and addresses. Guests can still
  turn their orders into an account with a link sent to their email address. Contact
  messages and gift cards sent to an address are also shown only once it is confirmed.
- **Messages about affiliate payouts must come from the payout provider.** If your PayPal
  payout account had no Webhook ID, or the store had no active payout account, someone who
  knew a payout's PayPal batch number could mark it as completed or failed. No money moved.
  Such messages are now ignored, and Spwig keeps asking PayPal for the status every hour.
  Genuine messages from PayPal and Airwallex, which were always rejected if the account had a
  Webhook ID or secret, now work. **Check after upgrading:** compare your completed PayPal
  payouts with PayPal.
- **Text in a form can't run as a script** on the form builder page.
- **Accounts with two-factor authentication always need a code.** A password alone
  no longer signs them in anywhere, including through the headless storefront API.

### Added

- **Headless storefront address.** Set the address of a separate storefront in Site
  Settings, so that links in account emails point to it.
- **Backups and restores.** A full backup holds the database, media files and
  downloadable products. Before this release every backup failed and the Restore button
  did nothing.
  - **A restore can be undone.** The store closes for a few minutes, makes a safety
    backup first, and switches to the restored data only once all of it has loaded.
  - **Charges and messages wait for you.** After a restore, subscription payments,
    payouts, scheduled emails and similar jobs stay paused until a store owner has
    checked the store and resumes them. Every admin page says so until then.
    Subscriptions keep their newest state, so customers who have paid, paused or
    cancelled since the backup are not charged again.
  - **Encrypted backups** also hold the server's settings and keys. Add
    `BACKUP_PASSPHRASE` to the `.env` file and keep a copy somewhere else. Then run
    `docker compose up -d && docker compose restart nginx` in the same folder. Only
    restarting the store is not enough. A schedule with encryption switched on fails
    until this is done.
  - **Moving to a new server:** use the commands `restore_backup` and
    `resume_automation`.
  - **If you wrote your own compose file,** shop and celery need a volume at
    `/app/backups` or `/app/logs`. Without one, backups stop with a message that says
    so. Stores set up with our installer need nothing.
  - **Known limits.** Media files stored in S3 are not included: such stores should
    choose *Database Only*. Orders and payments made after the backup are not in the
    restored store, only in the safety backup. A few emails can go out twice. If a
    customer changed their card or add-ons after the backup, check their subscription
    before you resume.

### Changed

- **Affiliates earn on the sale value.** A percentage commission is now calculated after
  vouchers, as it already was after sale prices. With a 50% voucher it was twice as high as it
  should be. Existing commissions don't change. **Tell your affiliates** if this matters to them.
- **Online orders that are never paid are cancelled after about 24 hours,** once the payment
  provider confirms that they can no longer be paid. Their items and voucher codes are then
  free again. This applies only to orders placed after the upgrade, and never to cash or
  bank transfer orders.

### Fixed

- **Affiliates earn only on customers they sent.** If anyone had clicked an affiliate link in
  the last weeks, every delivered order earned that affiliate a commission. Now the customer's
  own click is recorded when they order. **Check before you pay commissions out:** filter the
  pending ones by *Customer's own click: Not recorded* and reject those the affiliate did not
  earn. Orders placed before the upgrade have no recorded click, real referrals included. They
  earn nothing when they are delivered later, so add the real ones by hand. If you mark orders
  as delivered in bulk, or your carrier reports them, the commission follows only when the
  order is saved again.
- **Products can be saved in every admin language.** In languages other than English, parts of
  the product form were missing, and saving could fail. Details of images, customers, stock
  and subscriptions were missing too.
- **Guests keep their cart when they start to pay.** Once the payment form had opened, a
  reload, a step back or another try after a declined card showed an empty cart. The
  same happened to customers who created an account during checkout.
- **The order is what the customer last saw.** If they started to pay, went back and
  changed the address, their contact details, the size or the product at the same total,
  the paid order still had the old details.
- **Vouchers keep their discount when the cart changes.** If a customer had started to pay
  and then changed the cart, a single-use code took nothing off and was used up anyway.
- **Once-per-customer vouchers work once per customer.** A guest who created an account
  could use the same code again.
- **Custom designs stay with the order** if the customer changes something before paying.
- **Customers can try again after a declined payment.** Their own first try could block a
  single-use voucher or the last item in stock. They can also switch to another payment
  method.
- **One order has one open payment.** Starting to pay twice could leave two payments open,
  and a customer who finished both was charged twice. Earlier payments are now cancelled
  with the payment provider first. Square payment links and Razorpay payments can't be
  cancelled. If one of those arrives late, the order gets a private note.
- **Cancelling an unpaid order frees everything it held.** The payment is cancelled with the
  payment provider, and stock, gift cards and voucher codes can be used again. Before, a
  single-use code was lost, and the customer could still pay for the cancelled order.
- **Items are no longer sold twice** if a cart's reservation runs out at the moment the
  customer pays.
- **Only what was paid for leaves the cart.** If a customer added something while their
  payment was on its way, it disappeared from the cart, and a subscription added then was
  started without being paid for. Items now leave the cart as soon as they are ordered, also
  with a bank debit, bank transfer or cash, so that nobody orders them twice by mistake.
- **Order confirmations are sent when the order is paid,** not when the payment form opens.
  Customers got one for every try, even if they never paid. The email now lists the items,
  the delivery address and the discount. Orders paid in cash or by bank transfer are
  confirmed right away.
- **Bank debits that fail are noticed.** The order is cancelled, its items and voucher are free
  again, and the customer gets an email. Debits that go through are noticed too if the payment
  provider's message gets lost.
- **Customers are told about refunds.** Refunds made in the admin or the Merchant app, and
  partial refunds at the till, sent no email. It now says how much was refunded and where to.
- **Orders you accept in bulk are confirmed too.** The same goes for orders you buy a shipping
  label for.
- **Links for guests work.** The links to create an account, in the order email and in the
  invitations you send, and the link to look up orders led to a page that doesn't exist.
- **Orders show the shipping method the customer chose.** You could only see what it
  cost, so local pickup and free delivery looked the same.
- **Bundles stay complete when their quantity changes.** If a bundle has two or more of a
  part, customers who changed the quantity in the cart paid for complete sets and some parts
  were missing from the order. The same bundle in another size is now a line of its own.
  **Check after upgrading:** compare the parts of open bundle orders with the bundle.
- **Signing in with a full cart keeps it right.** If the same product, gift card or bundle was
  in both carts, stock stayed reserved for good, a gift card lost its recipient, or parts of
  the bundle were missing.
- **The number on the cart icon stays** when a voucher is applied.
- **Several guests on the same network can check out at once.** They shared a limit of 60
  requests a minute, and a page waiting for a payment uses half of that. Cart, checkout and
  reading the catalog on a headless storefront now have higher limits. Voucher and gift card
  codes can't be tried any faster.
- **Paid orders no longer stay unpaid.** Payments without card digits, such as GrabPay
  and PayPal, could not be recorded, so the customer was charged and the order stayed
  unpaid. The same happened when a customer paid with Stripe and nothing checked the
  payment afterwards. The confirmation page and Stripe's webhooks now do. **Check after
  upgrading:** compare the successful payments in your payment provider's dashboard with
  your unpaid orders.
- **Successful payments are no longer marked as failed.** This could happen when a
  headless storefront confirmed a payment that was already complete, when the payment
  provider could not be reached for a moment, or when a message about an earlier
  declined attempt arrived late.
- **A payment that went through can't be cancelled.** It is recorded instead. If money
  arrives for an order that was already cancelled, the order gets a private note.
- **Gift cards and store credit are collected for the right order.** If a customer
  changed their cart after starting to pay, the gift card lowered the price but was never
  charged. Orders that are only partly paid now say so, with a note about what is owed.
  When you have collected the rest, use **Mark as Paid** on the order.
- **Paid and refunded amounts show the right currency.** In stores that don't sell in US
  dollars, orders listed them as USD. The figures were right. Existing orders are
  corrected when you upgrade.
- **Gift cards are released when a payment is abandoned or cancelled.** Their balance
  could stay reserved for good.
- **Update the Stripe component to 1.5.3, PayPal to 1.3.2 and Razorpay to 1.0.1** to get all
  payment fixes, including Stripe's hosted checkout page and refunds of PayPal orders.
  With Stripe 1.5.3, one payment method that Stripe refuses no longer blocks the whole
  checkout.
- **Shipped goods leave your stock.** Marking an order as Shipped or Delivered lowers the **on
  hand** and allocated numbers and records the movement, in the admin, the merchant app and the
  API. If you set an order back to Processing, its goods are put back.
- **Editing an open order keeps your stock right.** If you change the quantity of an item, or
  add or remove one, the allocated number follows. Simple products that track stock can be added
  and changed again: the order page always said that 0 were available. For variants it did not
  check the stock at all.
- **Editing an open order keeps its tax and discounts right.** Spwig added 10% tax to orders that
  had none, dropped the voucher the customer had used, charged the parts of a bundle on top of it,
  and forgot what a customer's choices cost, for example an engraving. Now it calculates like at
  checkout. Adding a voucher to an order works again. **Check your orders:** look at open orders
  that you have edited, and at tax that your store doesn't charge.
- **Cancelling a paid order frees its stock.** Its goods stayed allocated and could not be sold
  again. If you set a cancelled order back, its goods are reserved again. The upgrade doesn't free
  the goods of orders you cancelled earlier, because you may have corrected that stock already. If
  a product has more units allocated than your open orders need, lower that number on its stock
  page.
- **Refunding an online order at the till** no longer adds goods to your stock that never left it.
- **Packing slips, pick lists and customs forms** leave out units that were refunded before shipping.
- **Sales velocity and reorder suggestions work.** Every product was shown as selling 0 a day,
  and the suggested quantity was 0. They are now calculated from your orders, including earlier
  and imported ones and sales at the till.
- **Old visitor records are cleaned up faster** in stores with very many of them.
- **The last items in stock can be bought.** Checkout refused them, because it counted
  the items in the shopper's own cart as taken.
- **The till refunds each item once.** It accepted negative quantities and could refund
  the same item again and again.
- **The till never pays back more than is left.** If a part of a sale had been refunded before,
  a full refund or voiding the sale paid back the whole total again, counted it in the shift and
  returned all items to stock again. The items of a discounted sale could be refunded for more
  than was paid, and a second tap could refund a sale twice. The cashier now sees how much is
  left, and confirms again to refund exactly that. Partly refunded sales can't be voided.
  **Check your shifts:** look at sales that were refunded more than once.
- **Refunds never add up to more than was paid.** The admin forgot cash that the till had paid
  back, so an order could be refunded twice without anyone noticing. The till could also pay out
  orders that were never paid. Every refund now counts all earlier ones, also if two people refund
  the same order at the same moment. **Check your refunds:** look at orders that were refunded both
  at the till and in the admin or the Merchant app. Before 1.7.0, setting a refund to Completed in
  the admin paid nothing, so such refunds don't count. If you paid one of them yourself, record it
  in the list of refunds.
- **The till only says that money went back if it did.** Refunds to a card that was used on a
  connected card terminal, and refunds to a gift card, were only recorded. Now they are paid. If
  that isn't possible, the cashier is told. **Check your sales:** customers whose refund at the
  till went to a card terminal or a gift card may still be waiting for the money.
- **Refunds whose payment provider doesn't answer stay open.** Before, such a refund could be paid
  and not recorded, or paid again on the next try. Refund the same amount again to finish it, or
  look in the provider's dashboard and choose in the list of refunds whether it was paid.
- **You can record refunds that you have paid yourself,** for example in cash or on a card
  terminal. Add one in the list of refunds with the status **Completed**. Refund online payments
  in Spwig and not in the dashboard of your payment provider: Spwig doesn't see refunds made there, or a
  refund that the provider accepts and cancels days later.
- **Orders that are refunded in full before shipping are closed,** and their goods can be sold
  again.
- **Gift cards bought with an order are no longer valid after a full refund,** unless they have
  been used. Before, this only happened if you set the order to Refunded yourself. **Check your
  gift cards:** look for cards from orders that were refunded at the till or in the Merchant app.
- **Mark as Paid counts gift cards and store credit once.** For orders that were partly paid with
  them, the paid amount was too high.
- **Voided sales are counted once.** They lowered the sales of a shift and counted as a refund too.
- **Orders with refunds can't be marked as paid, unpaid or pending,** which hid the refund.
- **The order list records who changed orders.** Each order gets a private note if you mark
  several as Processing, Shipped or Delivered at once.
- **Site Settings can be saved after a sale at the till.** Spwig took sales without a recorded
  currency for orders in a foreign one, and refused every change with "Cannot disable
  multi-currency". Imported orders could cause it too.
- **Print files for customized products are created again.** Saving them failed, so orders
  with a customer's own design had nothing to print. New orders get them automatically. **For
  open orders:** go to *Customizable Products > Design Snapshots*, select the designs and run
  *Create missing print files*. The files appear in the Media Library. Saving a thumbnail in
  the design editor works too.
- **Testing a shipping provider's connection** no longer ends in an error when the connection
  works.
- **Cloning a voucher keeps its product and category limits.** The copy was valid for every
  product. **If you have cloned such vouchers, check the copies.** A cloned voucher with "days
  valid" now starts on the day you clone it.
- **The shipping method wizard lets you choose pickup locations.** The list was empty on the
  first visit. Sending the last page twice no longer creates a second method that is free
  worldwide, and wrong delivery times show a message instead of an error page. Two options
  that never did anything are gone: *Requires Shipping Address* and *Enable Rate Caching*.
- **The form builder saves a form completely or not at all.** New fields never reuse the name
  of another field, and a rule can't lose the field it acts on.
- **Subscription lists load faster** in stores with many subscriptions.
- **"Continue with Google" and "Continue with Microsoft" work.** Since 1.0.0, the store's
  security policy stopped the step to the provider in every browser. The same fault kept you
  from connecting email accounts, cloud storage for backups and social networks, and stopped
  search terms that lead to another website.
- **Admin pages that failed open again:** a single licence key, gift card transaction or page
  tier, the domain settings of a store without a domain, and duplicating a newsletter. Revoking
  licence keys also ends them on the customer's devices. Pages with an icon chooser, for example
  menu items, could stop a server process.
- **Adjusting stock in the Merchant app** can load the list of warehouses again.
- **Exporting analytics to CSV and PDF** works.
- **More than one affiliate program** can be created through the API.
- **Each visitor's own IP address is used behind the web server,** so rate limits
  and security logs apply to the right person.
- **Creating an API token in the admin works again.** New tokens were saved without a
  value, and creating a second one failed.
- **Searching reward redemptions** no longer fails with an error.
- **Three daily jobs work again.** Deleting old visitor records could use up the server's
  memory in stores with many visitors. Clearing expired trusted devices ended with an error,
  and the usage of Spwig's hosted services was not updated.
- **The customer account API works again.** The dashboard, statistics, insights,
  lifetime value, loyalty status and favorites returned an error for customers on a
  headless storefront.
- **Loyalty progress works again,** and counts the same orders as tier upgrades do.

Thanks to Axel1899, who reported the missing role checks on orders, shipping and
Domain & SSL, the unchecked payout messages, and the voucher and referral issues fixed
in 1.9.0.

## [1.9.0] - 2026-12-06

Introduces **Members** — a built-in members club. A store can offer member-only
pricing, keep products or prices members-only, and run the whole thing as a free
or paid, invite-only or open-join club. Included on every edition, Community
included.

**Upgrading.** This release adds new tables, so the upgrade runs its database
migrations automatically on first boot — no manual steps, and nothing is renamed
or removed. The Members features stay completely dormant until you create your
first membership tier, so existing stores see no change to pricing or the
storefront until you choose to switch it on.

### Added

- **Members club.** A new Members area in the admin where you create membership
  tiers and decide what each one unlocks. You can set a tier up fully before you
  launch it — shoppers see nothing until a tier is live.
- **Member-only pricing.** A tier can give members a percentage off the regular
  price, or a per-product member price list. A member always pays the better of
  the member price and any active sale, so a member discount never stacks on top
  of a sale and erodes your margin. The price a member sees on the product grid,
  the product page, in the cart and at checkout is always the price they are
  charged — it can't drift between the page and the till.
- **Member-only products.** Per product, or store-wide, you can keep a product
  fully public, hide its price behind a members-only prompt, show the price but
  block Add to Cart for non-members, or hide the product from non-members
  altogether. The block is enforced at checkout as well as on the page, so it
  can't be worked around by a stale link or a lapsed membership.
- **Turn customers into members.** Convert existing customers to a tier in bulk
  from the customer list, or let shoppers join themselves. Paid tiers are sold as
  a recurring subscription through Spwig's existing subscription billing: the
  membership activates on the first successful payment and lapses automatically
  when the subscription ends.
- **Invitations and an approval queue.** Invite people to a tier by email, or let
  members invite others up to a per-tier quota. Requests to join a gated tier land
  in an approval queue where staff approve or reject each one, with the full
  history recorded. Invitation and approval emails are included and translatable.
- **Delegatable to staff.** The Members admin slots into staff roles like every
  other area, so you can grant a staff member view-only or full access to
  memberships without handing over the rest of the store.

### Fixed

- **The mobile device limit is enforced before a session is issued.** The
  per-user device limit for the Spwig Merchant app was only checked *after* a
  login token had already been minted, so an over-limit device could still be
  signed in. The limit is now checked during two-factor verification and an
  over-limit device is refused up front.
- **The Merchant app shows your real brand colour.** The Admin API that themes
  the Spwig Merchant app returned an empty primary colour; it now returns the
  store's configured brand colour (falling back to the Spwig default), so the app
  matches your branding.
- A batch of correctness and robustness fixes across the Spwig Merchant Admin API,
  the POS API, shipping retries and referrals — surfaced by Spwig's continuous
  automated code review and each reviewed before merge. No merchant-visible
  behaviour change beyond the two items above.

### Security

- **Domain & SSL is owner-only.** Any staff account with admin access, whatever
  its role, could change the store's domain and upload a replacement security
  certificate through the Domain & SSL settings. Domain & SSL is now limited to
  superuser (store owner) accounts, and the Setup Wizard now needs full Settings
  access. Staff without access no longer see the Domain & SSL tab, the "SSL Not
  Configured" banner, or the Setup Wizard banner and menu link.
- **Per-customer voucher limits are enforced at checkout.** A customer could use
  a "once per customer" code more than once by applying it to several carts
  before checking out any of them. Checkout now re-checks the limit, for guest
  checkouts too (by email address). A payment attempt that fails at the payment
  provider no longer leaves an unpaid order behind holding the customer's code.
- **Referral rewards are revoked when an order is fully refunded.** Refunding an
  order in full didn't revoke the referral reward it had earned, so the reward
  stayed spendable after the money was returned. A full refund now revokes it,
  as cancelling the order already did. A partial refund keeps the reward,
  matching how loyalty points and affiliate commissions are handled.

Thanks to the independent security researcher who reported these issues
responsibly.

## [1.8.3] - 2026-11-22

A dependency-maintenance release: the platform's Python dependency stack is
refreshed to current patched versions, each bump validated by the full test
suite. No application-behaviour changes.

**Upgrading.** No database migration and no manual steps — a straight image
swap. Nothing is renamed or removed.

### Security

- Dependency refresh, each bump validated by the full test suite: **gunicorn
  27.0.1** (production application server — adds RFC 9112 request-smuggling
  hardening), **Django REST framework 3.18.3**, **celery 5.6.3**,
  **channels-redis 4.3.0**, **dnspython 2.9.2** (email-deliverability DNS
  lookups), **google-api-python-client 2.202.0** (Gmail), **django-cors-headers
  4.9.0**, **django-compressor 4.6.0**, **django-environ 0.14.0**, and
  **Brotli 1.2.1** (pre-compressed static assets).

### Fixed

- The in-app changelog renderer now keeps a wrapped bullet's continuation lines
  with the bullet, instead of splitting them into separate paragraphs.

## [1.8.2] - 2026-10-23

A maintenance release: a refreshed dependency stack plus a batch of correctness
and permission fixes, the majority surfaced by Spwig's continuous automated code
review and validated by the full test suite.

**Upgrading.** No database migration and no manual steps — this upgrade is a
straight image swap. Nothing is renamed or removed.

### Security

- **Admin notification badges now fail closed.** The counters in the admin sidebar
  (new orders, low stock, available platform updates and the rest) are filtered
  against each staff member's permission categories. A badge key that was missing
  from that map used to be shown to *every* staff member regardless of role. In
  practice one key was unmapped — the available platform version — so staff without
  system access could see it. The map now covers every badge Spwig emits, and any
  future unmapped key is withheld by default instead of exposed.
- Dependency refresh, each bump validated by the full test suite: cryptography
  50.0.1 (signing and secure integrations), redis 8.1.0 and django-redis 7.0.0
  (cache and session layer), gunicorn 26.2.0 (production application server),
  dj-rest-auth 7.2.0 (REST authentication), dnspython 2.9.0 (email-deliverability
  DNS lookups) and google-api-python-client 2.201.0 (Gmail sending).

### Fixed

- **Low-stock badge honours per-location thresholds.** The low-stock counter now
  uses each stock item's own low-stock threshold where one is set, falling back to
  the product's threshold otherwise. It previously always used the product-level
  value, so per-warehouse thresholds were ignored and the badge could under- or
  over-report.
- **Pickup locations save correctly in the shipping-method wizard.** Choosing
  pickup points for a local-pickup shipping method now works. The wizard was
  converting location IDs to numbers, but locations are identified by UUID, so the
  selection was discarded. The picker now stores and redisplays the chosen
  locations.
- **Zero-size area conversions.** Converting an area of exactly zero between units
  now returns zero rather than an empty value.
- **Clearer failure for an empty character set.** Internal code generation now
  reports a descriptive error when handed an empty character set, instead of
  failing with an opaque index error.

### Changed

- **Complete API reference.** Every operation in the published OpenAPI contract
  (`api-schema.yml` / `api-schema.json`) now carries a declared tag and
  description, so the admin, agentic-commerce, bookings and visibility endpoints
  are grouped and documented alongside the rest instead of appearing untagged.
  Cart response typing was corrected at the same time. This affects generated SDK
  clients and the API documentation only — no endpoint behaviour changed.

## [1.8.1] - 2026-09-08

A follow-up to the Campaign Studio launch. Its headline is an **email
deliverability** improvement — keeping a bad marketing campaign from ever putting
your critical transactional mail (order confirmations, password resets) at risk —
bundled with a broad **platform-wide correctness and security hardening** sweep
across payments, orders, cart, accounts and more, the great majority surfaced by
Spwig's continuous automated code review and validated by the full test suite.

**Upgrading.** Applies one small database migration automatically (an email-account
field); no manual steps and no breaking changes. Existing single-account stores are
completely unaffected — the new routing only activates once you configure a separate
marketing account.

### Added

- **Separate marketing and transactional sending reputation.** Email accounts now have
  a **sending purpose** (transactional / marketing / both). Configure a dedicated
  marketing account and Spwig automatically routes campaigns, journeys, newsletters,
  cart-recovery and other consent-based mail through it, while order confirmations,
  password resets and verification stay on your transactional identity — so campaign
  complaints or bounces can't drag your must-deliver mail into spam. Self-hosted stores
  get a guided **"Marketing sending domain"** setup (a second sender on its own
  subdomain with its own DKIM key) reachable from the email-account list and a Campaign
  Studio dashboard nudge. A built-in safeguard refuses any change that would leave the
  store with no transactional-capable sending account.

### Changed

- Cart-recovery emails are now correctly classified as marketing, so they respect the
  recipient's marketing opt-in (and carry the standard unsubscribe footer) rather than
  sending as transactional mail.

### Fixed

- The email-account admin's **DKIM DNS-record** panel now renders the record correctly
  (it previously failed silently and showed an error placeholder).

- **Platform-wide correctness and security hardening.** This release also rolls up a number of fixes across the platform validated by the test suite — including two **critical** ones, in the payment
  API/webhook handling and the built-in email server. Hardened areas include:

  - **Payments** — webhook and API-view handling, provider loading/reloading, the setup
    wizard, the payment dashboard, serializers, admin, and country-based method
    availability.
  - **Email** — the built-in SMTP server (critical), plus admin account actions (now
    permission-gated) and related endpoints.
  - **GeoIP** — request tracking, daily-stats backfill, browser-hint detection, and the
    client and views.
  - **Orders** — status-label translation, address handling, test-order detection, and
    the order views and admin.
  - **Cart** — cart views and serializers, the wishlist, product recommendations, and
    guest-cart ownership handling.
  - **Form builder** — form rendering and admin, plus tighter upload validation
    (rejecting active-content SVGs).
  - **Product feeds** — CSV formula-injection protection and provider-credential
    validation.
  - **Accounts** and **SEO generation** — assorted correctness and validation fixes.

  Under the hood, the OpenAPI schema (`api-schema.yml`) was regenerated to match the code.

## [1.8.0] - 2026-08-31

The biggest Spwig release yet. Its centrepiece is **Campaign Studio** — a
complete email-marketing suite built right into the admin, so merchants can
design, automate, send and measure marketing email (and stop paying a
third-party service for it) without ever leaving Spwig. Around that headline,
1.8.0 lands a large platform-wide **security-hardening** pass and a broad
**stability and correctness** sweep — the great majority of both surfaced by
Spwig's continuous automated code review and validated by the full test suite.

Campaign Studio ships in **every edition, Community included** (email goes out
through your own configured mail gateway), and is released as **Beta** while we
gather real-world feedback.

**Upgrading.** The normal update applies this release's new database migrations
(in the new email-marketing app and the email subsystem) automatically — there
are no manual migration steps and no breaking API changes. All public API
additions are backward-compatible, and older SDK/integration clients are
unaffected.

### Added

- **Campaign Studio — a complete email-marketing suite built into Spwig (Beta).**
  Design, send, automate and measure marketing email without leaving the admin
  or paying for a third-party service like Mailchimp. Available on every
  edition, Community included; email goes out through your own mail gateway, so
  your list and your sending stay yours. Reach it from the new **Campaign
  Studio** entry in the Marketing menu.
  - **Visual email builder.** Compose campaigns from drag-and-drop content
    blocks — headings, text, images, buttons and layout structure — with shared
    style, typography and colour controls that match the rest of the admin. A
    live preview renders in your store's own theme, so an email looks the way it
    will actually arrive.
  - **Commerce blocks that pull in live store content.** Drop in real products,
    a **discount code**, a **gift-card promotion**, or your latest **blog
    posts**, chosen with built-in pickers — no copy-pasting links or prices.
  - **Personalization.** Merge fields let you greet each recipient by name and
    tailor content per contact, with safe handling so a stray field can never
    break a send or leak data.
  - **Audiences & segmentation.** Build dynamic segments with a visual rule
    builder — targeting on customer activity and spend, subscriber tags, and
    signals from **loyalty, affiliate and RFM** (recency/frequency/value)
    data — and seed ready-made starter audiences in one click. Contacts unify
    registered customers and anonymous leads in one list.
  - **Grow your list from the storefront.** A storefront newsletter signup feeds
    subscribers straight into Campaign Studio, and you can bulk-import existing
    contacts from **CSV or Excel** (with names and tags).
  - **A/B testing.** Test subject lines and content and let Campaign Studio pick
    the winner automatically, with real statistical-significance scoring rather
    than guesswork. A/B works across one-off sends, **recurring campaigns** (per
    occurrence) and individual **journey steps**.
  - **Triggered journeys.** A visual canvas builds multi-step automations with
    branching logic, driven by real store events — **abandoned-cart recovery,
    win-back for lapsing customers, post-delivery review requests, back-in-stock
    follow-ups,** plus signup and order triggers. Journeys can be exported and
    imported to share or reuse.
  - **Recurring campaigns.** Schedule newsletters and digests that assemble
    themselves — a "new since last send" mode surfaces only products and blog
    posts added since the last edition, and a freshness policy can hold or skip
    a send when there's genuinely nothing new to say.
  - **Campaign analytics & revenue reporting.** Every campaign gets a report
    with an engagement time series, a link-level click map showing exactly what
    got clicked, and per-recipient activity. Campaign Studio also attributes
    real **revenue, orders, average order value, revenue-per-email and ROAS**
    back to each campaign (and to each journey), so you can see what your email
    actually earns.
  - **Deliverability & compliance built in.** One-click unsubscribe (RFC 8058
    `List-Unsubscribe`), a visible unsubscribe footer on every campaign, DKIM
    signing and an automatic plain-text version keep you the right side of inbox
    rules and consent law. Every send is double consent-gated and honours the
    customer's communication preferences.
  - **Automatic list hygiene.** Bounces and spam complaints are ingested from
    your provider and suppressed automatically — with soft-bounce thresholds and
    a suppression dashboard — so you stop mailing dead or hostile addresses and
    protect your sender reputation.

- **More reliable email delivery under the hood.** The engine that sends every
  message — order confirmations, password resets and now marketing campaigns —
  was reworked to put transactional mail first: time-critical emails always take
  priority over bulk campaigns, each sending account has its own per-minute
  budget, and a retry-and-recovery sweep automatically re-sends anything left
  stuck mid-flight. The result is steadier delivery and fewer surprises when a
  big campaign and a rush of orders land at the same time.

### Security

1.8.0 is a large, platform-wide security-hardening release. The great majority
of these fixes were surfaced by Spwig's continuous automated code review, then
human-reviewed and validated by the full test suite. There are essentially no
dependency changes in this release — this is hardening of Spwig's own code, not
a dependency refresh.

- **Richer storefront content is sanitized more strictly.** Spwig's content
  sanitizer — which cleans merchant- and staff-authored rich text before it
  reaches shoppers — now scrubs inline CSS against a strict allow-list of safe
  styling properties and enforces real sandboxing on any embedded frame,
  dropping frames that request the ability to break out of the sandbox, navigate
  the top window, or spawn unsandboxed pop-ups. This closes several
  cross-site-scripting and page-hijack vectors on marketing and content pages
  that non-owner staff can edit.
- **GDPR cookie-consent export is injection-safe.** Visitor-supplied fields in
  the cookie-consent audit export (such as the browser user-agent) are now
  neutralized so they can never be interpreted as a live formula when the
  exported file is opened in a spreadsheet — closing a CSV/formula-injection
  risk in a compliance export.
- **Storefront search click-tracking respects ownership.** The search analytics
  click endpoint now verifies that the caller actually owns the search it is
  recording, so one shopper can no longer register activity against another's
  search session. The same search surfaces now reject nonsensical numeric
  input — non-finite or negative price filters and out-of-range result limits
  are clamped or refused before they reach the database.
- **Outbound webhooks and gateway callbacks are protected against server-side
  request forgery.** Webhook destination URLs are validated — and re-validated
  at delivery time — to reject internal, loopback, and cloud-metadata addresses,
  closing an SSRF vector and defending against DNS-rebinding. Delivery-event and
  bounce callbacks are now scoped to the account whose signature verified,
  rate-limited, and size-capped, and the mail gateway's management key is only
  ever sent to the operator-pinned trusted address.
- **Email campaign subject lines can no longer run template code.** Campaign
  personalization now flows exclusively through an allow-listed set of safe
  merge fields (first name, store name, unsubscribe link, and so on) resolved by
  plain text substitution, closing a server-side template-injection vector on
  the subject line and keeping merged values escaped and header-injection-safe.
- **Sensitive admin actions require the right permission, not just staff
  access.** Operational and destructive management endpoints now gate on an
  explicit permission rather than merely proving admin-site access,
  login-required forms reject anonymous submissions, and the admin-path guard
  correctly recognizes every supported language prefix so protection is never
  bypassed by a locale in the URL.
- **API tokens are scoped to their purpose.** The help-system's admin metadata
  endpoint now accepts only tokens actually issued for the help system, so a
  webhook or integration token can no longer read data outside its remit.
- **Less sensitive data in logs, exports, and emails.** Crash/error reports now
  redact sensitive request headers and values before they are recorded, an
  internal debug context view escapes request-derived data, and
  region-restricted products can no longer leak into an email sent from a store
  whose home market doesn't sell them.
- **Hardened input handling against denial-of-service.** Bulk subscriber imports
  enforce their row cap while parsing (so a small, highly-compressible file
  can't balloon into millions of rows), product-feed generation and webhook
  payloads are bounded and cap their batch sizes, and numerous endpoints now
  clamp or reject malformed, oversized, or negative parameters before acting on
  them. Path-prefix matching was also tightened so an unrelated URL can no
  longer be mistaken for a protected one.

### Fixed

- **Currency and locale correctness across the store.** A pass through the
  currency and locale layer fixes a helper that ignored the currencies
  configured in Site Settings, tightens the currency context, template tags,
  endpoints and the supported-currency model, and corrects a language fallback
  that previously hard-coded every language missing from the configured list —
  so the currency selector, prices and translated language names all reflect
  what the merchant actually set up.
- **Merchant app sales figures read correctly.** In the Spwig Merchant mobile
  app, the daily sales chart could show 0 while the headline total was correct,
  because cross-currency orders without a stored conversion rate zeroed each
  day's revenue; the daily breakdown now falls back the same way the headline
  figure does. Product Performance and Top Products also now carry a
  correctly-sized product thumbnail instead of a full-resolution image or none
  at all.
- **Exchange-rate refresh runs reliably.** Correctness fixes across the
  exchange-rate providers (the scheduled rate fetch, the Fixer and Open Exchange
  Rates integrations, the provider browse/admin screens and the rate API) make
  automated currency-rate updates more dependable.
- **Storefront search and search analytics.** A round of fixes to the search
  service, fuzzy matching, the engine setup wizard and the analytics service —
  including scoping the click-count query to only the terms actually shown —
  makes on-site search more robust and its analytics counts accurate.
- **Blog routing and rendering.** The catch-all single-segment blog URL no
  longer shadows more specific blog routes, a custom blog template that
  references an unknown or unmatched placeholder now degrades gracefully instead
  of erroring, and a broad correctness pass lands across blog background tasks,
  the setup wizard, serializers and the front-end and admin views.
- **Page Builder element handling.** Element definitions with unexpected content
  no longer crash the tooling, the element-validation command now exits with the
  right status when it reports problems, the element registry refreshes
  correctly, and a set of fixes hardens the Page Builder admin and its
  middleware.
- **Themes, header/footer and menu builders.** Syncing theme metadata no longer
  fails when a server sends an empty value for a required field (the stored
  value is preserved), a design cache-clearing path that left stale entries
  behind is corrected, and reliability fixes land across CSS/token generation,
  the header-and-footer models and admin, the menu builder API, and widget
  preview and rendering.
- **Media Library.** Setting up the built-in media presets no longer crashes on
  a duplicate, rendering a submitted media-picker field no longer errors, and
  the media services, serializers and video-conversion command get a round of
  robustness fixes — so browsing, picking and converting media is more
  dependable.
- **Custom forms and product feeds.** The Form Builder (admin, API and template
  tags) and the product-feed generator (feed service, admin and setup wizard)
  each get a correctness pass, so custom forms behave predictably and product
  feeds generate cleanly.
- **Merchant dashboard and analytics.** A substantial reliability pass through
  the merchant dashboard and its shop-analytics service, system-status and log
  views, plus the SFTP and Dropbox storage providers used for backups, makes
  dashboard figures and scheduled backups more dependable. Merchant dashboard
  pages are also no longer misclassified as storefront pages by the caching
  layer.
- **WhatsApp notifications use the approved template.** The WhatsApp/SMS
  template-send path was submitting a free-form message body instead of the
  approved message template; it now sends a proper templated message, so
  notifications deliver reliably outside the messaging session window.
- **In-admin help centre and documentation.** Fixes across help search
  (including regenerated semantic-search embeddings), the help views and
  serializers, and the help sync/packaging/export commands, together with a
  backfill of the translated help articles across every supported language and a
  refreshed feature list, keep the built-in help accurate and complete.
- **Platform-wide reliability pass.** Beyond the areas above, continuous code
  review drove a large batch of small correctness and robustness fixes across
  the platform core (settings, maintenance, error reporting, licence handling,
  system checks and background tasks), GeoIP, the SEO generator and the webhook
  serializers — individually minor, collectively a meaningful stability
  improvement.

### Changed

- **Installer 1.4.2 — measured container memory limits.** Following 1.4.1, the
  installer now sets memory limits from measured figures across a three-tier
  layout, fixing an out-of-memory loop in the background worker and bounding the
  standard tier so a busy install can't starve the host.
- **API schema regenerated to match the code.** The versioned API contract
  (`api-schema.yml` / `.json`) was regenerated over this release so the
  published schema — which the SDK type generator reads — stays in lock-step
  with the endpoints. Changes are additive; existing clients are unaffected.
- **README trimmed.** The editions comparison table was removed from the README
  in favour of a link to the Spwig starting-points, keeping the top-level docs
  focused.

## [1.7.5] - 2026-08-24

A maintenance release that smooths a few customer- and merchant-facing rough
edges and continues the reliability hardening of the messaging systems. Order
emails now link customers straight to their order, webhook subscribers only ever
receive events for changes that were actually saved, and a broad pass lands
across the email and SMS subsystems. Dependencies are refreshed to their latest
patched releases. Upgrading is drop-in — no manual migration steps and no
breaking API changes.

### Fixed

- **Order emails now link to the order.** The "view your order" link in the
  order confirmation, shipping, delivery and refund emails now points to the
  customer's real order-confirmation page (in their own language) instead of a
  dead address, so customers can open their order straight from the email.
- **Webhooks fire only after a change is saved.** Webhook deliveries are now
  dispatched after the triggering database change commits, so an integration
  never receives an event referencing an order (or other record) that has not
  been persisted yet — closing a rare race under load.
- **Email system hardening.** A round of fixes across the email subsystem
  (provider handling, DKIM signing, SMTP server control, theme integration,
  domain handling, translated-template import and the setup wizard) makes
  template management and sending more resilient — and per-template failures
  are now reported accurately instead of masking an overall error.
- **SMS sending hardening.** Correctness fixes in the SMS provider layer make
  recipient handling and provider selection more robust.
- **Translation webhook metadata.** The webhook category metadata no longer
  omits the existing translation webhook, so it is configurable as expected.

### Security

- Dependency refresh, each bump validated by the full test suite: Stripe 11.6.0
  and Django REST Framework 3.18.0, plus google-api-python-client 2.199.0 and
  patch updates to boto3, google-auth, google-auth-httplib2 and phonenumbers.

### Changed

- **Installer 1.4.1 — no more scheduler OOM on small hosts.** The background
  scheduler no longer OOM-loops on 4–6 GB hosts, and a leaner 4 GB tier is
  available for modest self-hosted installs.

## [1.7.4] - 2026-08-18

A fast follow-up to 1.7.3 — a small, focused release of admin refinements and
reliability fixes, most of them surfaced by our daily code reviews. Product
**reviews** and **subscription plans** get cleaner, tabbed admin editors;
storefront **page content** renders more reliably; the merchant's chosen
**theme** always loads even while it is being switched; and a round of
hardening lands across **email** and **webhooks**. Storefronts built on the
headless API can now serve **responsive images** that download at the size the
device actually needs. Upgrading is drop-in: changes to the public API are
additive and backward-compatible, and no manual migration steps are required.

### Added

- **Responsive image sources for headless storefronts.** The catalog API's
  image data now includes optional responsive *srcset* ladders (one per
  format — AVIF, WebP and the original), assembled from the sizes Spwig already
  generates. A storefront can pair them with a layout hint so the browser
  downloads an appropriately sized image instead of always fetching the largest
  file — so a small thumbnail no longer pulls a full-resolution photo. Existing
  API clients are unaffected: the new fields sit alongside the current image
  URLs and are simply ignored by older integrations.
- **Tabbed editor for product reviews.** The review admin is reorganised into
  tabs with an at-a-glance dashboard, making it quicker to moderate, respond to
  and publish customer reviews.
- **Tabbed editor for subscription plans.** Subscription plan settings are
  grouped into tabs on the change form, so pricing, billing and product options
  are easier to find and edit.

### Fixed

- **Storefront elements now load their styles reliably.** Carousels,
  testimonials and call-to-action blocks placed with the Page Builder now always
  pull in their stylesheet on the live storefront, so they render as designed.
- **Adding a page no longer errors.** Creating a page with a not-yet-set title
  no longer triggers a server error; partially-created pages are rolled back
  cleanly.
- **Page elements refresh correctly after an update.** The element registry's
  cache is now keyed per release, so newly shipped or updated storefront
  elements appear immediately instead of serving a stale definition.
- **The selected theme always loads.** A store's chosen theme CSS is now served
  even while the theme is inactive or mid-switch, preventing an unstyled page
  during a theme change.

### Security

- **Comment hardening on product reviews.** Customer review comments are
  escaped end-to-end, closing a cross-site-scripting vector on the review
  surface.
- **Email and webhook hardening.** A broad review pass fixed correctness and
  robustness issues across the email system (newsletters, OAuth, template
  rendering and management, sample data, provider handling — including a crash
  when a provider returned a non-JSON response) and the webhooks subsystem
  (delivery tasks, admin, the OpenAPI catalogue, and a missing `order.refunded`
  event in the published event list).

## [1.7.3] - 2026-08-16

An inventory and agentic-commerce release. Spwig gains first-class **warehouse
stock operations** — transfers, write-offs and physical recounts — and
**back-in-stock notifications** become more reliable so waiting customers are
told the moment an item returns. Merchants also gain **trust and spending
controls for AI assistants**, agent checkouts gain signed payment attestations,
a cancel path, and rotatable signing keys, **store-credit wallets** gain
audited manual adjustments and clearer refund history, and **subscription
renewals** now bill discounts and add-ons automatically. **Custom forms** are
hardened end-to-end — full server-side validation and enforced spam protection,
including invisible **reCAPTCHA v3**. And a new **Revenue Attribution**
dashboard shows merchants where their sales really come from — crediting every
order across the whole customer journey, with a live model switch that
re-attributes revenue instantly. The **admin gets a broad refresh** too —
card-based lists with quick bulk actions across orders, blog, brands and
collections, "SEO complete" badges, and a **more complete product editor** that
surfaces settings which previously existed but weren't shown. Upgrading is
drop-in: no manual migration steps are required.

### Added

- **Warehouse stock transfers, write-offs and recounts.** From
  **Stock Items**, merchants can now move stock between warehouses, record
  damaged or lost units, and reconcile on-hand quantities to a physical count —
  all as bulk actions on the selected items. Every operation is written to the
  stock movement audit trail, applies atomically, and will not move or remove
  units that are already reserved for open orders.

**Multi-market storefronts (region-aware content & navigation)**

- **Show different content and navigation by market.** A single Spwig store can
  now present different storefront content and menus depending on where a visitor
  is — served under clean market URLs (for example `/nz/`) — while keeping one
  catalogue, one theme and one login. This is a presentation layer, not a
  separate store: there is still one merchant and one admin.
- **Visibility Rules — one system to show or hide anything.** A shared rule engine
  lets you gate **page elements, menu items, and header/footer widgets** on the
  same conditions: market/region, language, currency, time and schedule, and
  per-visitor state (signed in, cart contents, device). Rules are grouped with
  AND/OR logic and reused across the store.
- **Author rules right where you design.** Attach and quick-create rules from the
  visibility control in the **Page Builder**, the **Menu Builder**, and the
  **Header & Footer Builder** — including on nested/dropdown menu items — with
  on-canvas chips showing what's gated.
- **Fast and SEO-safe.** Region and language decisions are baked into the cached,
  per-market page so search engines see stable content; rules that depend on the
  individual visitor (signed in, cart, device) are resolved per shopper without
  slowing the store or leaking one visitor's navigation into another's cache.
- **Preview as a market or visitor.** Preview the storefront as a chosen market,
  and as a signed-in or guest visitor with a cart, so you can see exactly what
  each audience will get before publishing.

**Agentic commerce (AI Shopping)**

- **Trust and spending limits for AI assistants.** Each assistant that contacts
  your store can now be promoted to *Verified* (removing its starter caps) or
  held at *Capped* with per-assistant limits — maximum order value, daily spend,
  which tenders it may use (discount codes, gift cards, digital goods) and a
  request rate limit — all editable from the assistant's page under **AI
  Shopping → Agent Identities**. Every change is written to the assistant's audit
  trail.
- **Signed payment attestations for agent orders.** When an AI assistant
  completes a purchase, Spwig now issues a merchant-signed AP2 *Payment Mandate*
  alongside the existing Checkout Mandate — durable, verifiable evidence of the
  payment for dispute protection, carrying no card details.
- **AI assistants can cancel a checkout.** An assistant can now cancel a checkout
  it started, before it becomes an order, so abandoned agent carts resolve
  cleanly instead of lingering.
- **Rotatable agent signing keys.** Store operators can now rotate and retire the
  store's agentic signing keys with a publication overlap window, so keys can be
  rolled on a schedule (or in response to a concern) without interrupting agent
  traffic.

**Store credit (wallet)**

- **Manual store-credit adjustments.** Staff can now apply a signed correction —
  raising or lowering a customer's wallet balance — as a distinct, audited
  adjustment, separate from organic credits and spends. A decrease can never take
  a balance below zero, and every adjustment records who made it.
- **Refunds to store credit are itemised.** Money refunded to a customer's wallet
  is now recorded as a *refund* in their history rather than a generic credit, so
  refunds are easy to tell apart from rewards and promotions in statements and
  reporting.

**Subscriptions**

- **Discounts and add-ons are billed automatically on renewals.** Discounts
  attached to a subscription (percentage, fixed-amount or fixed-price, applied
  once, for a set number of cycles, or forever) and per-cycle add-ons are now
  applied on every renewal charge — folded into the amount billed, itemised on
  the billing record, and, for limited-duration discounts, counted down as they
  are used. Stacked discounts are summed and can never take a cycle below zero.

**Forms**

- **Invisible reCAPTCHA v3 on storefront forms.** Forms configured for reCAPTCHA
  now show Google's invisible v3 widget on the storefront and attach a verified
  token to each submission — bot protection with no extra click for customers.
  Only the public site key is sent to the browser; the secret is encrypted at
  rest and never leaves the server.

**Revenue attribution (Insights)**

- **See where your revenue really comes from.** A new **Insights → Revenue
  Attribution** dashboard credits every order across the *whole* customer
  journey — not just the last link they clicked. Revenue is broken down by
  channel (Email, Organic/Paid Search, Organic/Paid Social, Affiliate, Refer a
  Friend, Campaign, Direct), over time, and by campaign, with a customer-journey
  flow showing how buyers actually arrive.
- **Choose how credit is shared — and change your mind instantly.** Switch
  between Last touch, First touch, Linear, Time decay and Position (40/20/40)
  and watch revenue re-attribute across channels in place, with no reprocessing
  or waiting. Because every touch is kept, you can re-credit your entire history
  under a different model at any time. A headline figure confirms the total
  always reconciles to your net revenue.
- **Attributed vs. influenced.** An *Influenced* view credits every channel that
  played any part in a sale — surfacing the early-funnel channels (content,
  social, search) that last-click attribution hides.
- **Channels tag themselves.** Marketing emails, auto-shared blog posts,
  affiliate and refer-a-friend links, and campaign-tagged discount codes are
  attributed automatically; you can also tag your own links with standard UTM
  parameters. Attribution respects the storefront cookie banner — touches are
  only recorded with a visitor's analytics consent.
- **In the mobile app and as CSV.** The same attribution data is available over
  the admin API for the Spwig Merchant app, and the dashboard exports the
  current view to CSV.

**Staff roles & permissions**

- **Set a password and assign a role when you add a staff member.** The
  create-staff screen now takes an initial password and requires at least one
  role, so a new staff member can sign in and has exactly the access you chose —
  instead of being created with no password and no permissions.
- **Delegate far more of the admin to staff roles.** Areas that were previously
  owner-only can now be granted through a role — including bookings and the
  product configurator, product tags and pricing rules, themes and menus,
  loyalty, referrals and affiliates, vouchers, store-credit wallets,
  subscriptions, POS hardware, and staff and role management itself — so each
  person gets exactly the access their job needs.

**A refreshed admin experience**

- **Card-based lists with quick bulk actions.** The Orders, Blog posts, Brands
  and Collections lists have been rebuilt as scannable cards sharing a consistent
  toolbar — select several rows and apply an action to all of them at once. The
  Orders list also loads noticeably faster (a query that grew with the number of
  orders has been removed).
- **"SEO complete" at a glance.** Product, brand, collection and blog lists now
  show a badge indicating whether each item's search-engine details (title,
  description, image) are filled in, so gaps are easy to spot and fix.
- **Bulk customs preparation on the product list.** Flag which products are ready
  for international shipping and export their customs data as CSV, in bulk,
  directly from the product list.
- **Preference change-log at a glance.** The customer communication-preference
  change log is now compact and supports bulk actions.

**A more complete product editor**

- **Settings that existed but weren't shown are now on the product page.** Region
  availability, pre-order/backorder, shipping requirements, tags, page template,
  ship-to, and an out-of-stock override are all now editable directly on the
  product editor — no workarounds needed. (This also means saving a product no
  longer fails because one of these controls was missing from the form.)
- **Upload progress when adding images.** Adding product images now shows a
  progress indicator so you can watch large uploads complete instead of
  wondering whether they worked.

**Store settings, surfaced**

- **Communication & privacy preferences.** Marketing and transactional
  communication-preference settings (consent/GDPR, newsletter opt-in) are now
  editable from Site Settings and honoured across the storefront and account
  area.
- **Inventory & document settings that were dormant now take effect.** Low-stock
  alert thresholds and their real-time/digest gating, the stock-velocity window,
  the backorder seed quantity, and the PDF document logo are all wired up and
  applied.

### Fixed

**Admin**

- **Repaired admin pages that could error.** Opening a shipping method or a
  receipt template, reaching the add-staff-role screen, and viewing referral
  attribution cards where a referred customer had been removed no longer produce
  an error page.

**Inventory**

- **Back-in-stock notifications are now dependable.** Customers who asked to be
  notified when an out-of-stock product returns are emailed whenever the item
  becomes available again — including when stock frees up because a reservation
  is released or an order is cancelled, not only when new stock is received.
  Notifications are sent in the background so restocking stays fast, and each
  customer is notified exactly once.

**Subscriptions**

- **Recovered subscription payments are recorded reliably.** A renewal charge
  that failed and then succeeded on a later automatic retry is now correctly
  marked paid and recorded, and any limited-duration discount it used is counted
  down exactly once — previously a recovered payment could be silently lost,
  leaving a paid-up subscription stuck as past-due.

**Checkout**

- **Gift-card / store-credit-paid orders record the correct amount.** An order
  paid entirely with gift cards or store credit (no card charge) recorded twice
  its value as paid, which overstated revenue reporting and could leave such an
  order stuck as *partially refunded* after a full refund. The paid amount is
  now recorded exactly once. (No customer was ever over-refunded.)
- **Double-submitting checkout no longer creates a duplicate order.** If the
  "Place Order" request was submitted twice in quick succession (double-click,
  retry), the two requests could each create an order and reserve stock. Order
  placement is now serialised per checkout, so only one order is created and
  stock is reserved once.

### Security

**Forms**

- **Hardened form submissions end-to-end.** Custom forms now validate every
  submission on the server — required fields (including conditionally-required
  ones), field types, length, patterns and allowed choices are all enforced
  regardless of the browser, and only your form's declared fields are stored.
  Spam protection is now applied server-side (honeypot submissions are dropped;
  reCAPTCHA is verified when present — see *Added* for the storefront widget),
  and the public submission endpoint is rate-limited.
- **Safer file uploads.** Uploaded form files are checked by content, not just
  extension, with a strict block-list of executable/active types — closing a
  path that could host malicious files on your store's domain.
- **Webhook and export hardening.** Form webhooks can no longer be pointed at
  internal/private network addresses (SSRF), spreadsheet-formula injection in
  CSV exports of responses is neutralised, saved drafts can only be resumed by
  their owner, and the reCAPTCHA secret is no longer shown in page source and is
  now encrypted at rest.

**Staff roles & permissions**

- **Staff access is now deny-by-default.** A staff member with no role assigned
  no longer has the run of the admin — they have no admin access until you give
  them a role, and can only ever see and do what their role permits (store
  owners are unaffected). *After upgrading, assign a role to any staff member
  who should keep admin access.*
- **Sensitive data and actions require the matching permission.** Admin screens
  listing licence keys, gift-card codes, payment transactions, customer contact
  and marketing details, and affiliate earnings — and actions such as issuing
  refunds, adjusting stock, and creating or changing products and categories —
  are now gated to the appropriate role permission instead of being reachable by
  any staff account, both in the admin and over the Spwig Merchant app API. A
  staff member who lacks access to a screen is shown a clear message rather than
  a raw error.

## [1.7.2] - 2026-08-08

A payments and hardening release. Spwig adds **Razorpay** as a new payment
gateway for merchants in India and Singapore, and the payment gateway system
becomes fully modular — providers install as self-contained marketplace
components with no change to the platform core.
Alongside the new capability, our daily code reviews drove a broad round of
proactive enhancements and hardening across the merchant admin and mobile
API, referrals, wallet, subscriptions, single sign-on, payouts, and gateway
refunds. Upgrading is drop-in: changes to the public API are additive and
backward-compatible, and no manual migration steps are required.

### Added

- **Razorpay payments (India & Singapore).** Merchants registered in India
  or Singapore can now accept payments through Razorpay Standard Checkout —
  cards, UPI, netbanking, wallets, EMI and Pay Later in India, and cards and
  UPI in Singapore — settling in INR or SGD. Payments are verified and
  captured server-side, with full and partial refunds. Add it under
  **Settings → Payments** and install from the marketplace.

### Changed

**Payments**

- Spwig's payment gateways are now fully modular: adding a provider no
  longer touches the platform core, because each gateway is a
  self-contained marketplace component that declares its own checkout,
  webhook and key handling. Stripe, PayPal, Airwallex, Square and Revolut
  were updated to this model, so the gateway catalogue stays consistent and
  is quicker to extend — which is how Razorpay drops in cleanly.

### Fixed

**Merchant admin & mobile API**

- Proactive enhancements and hardening surfaced through our daily code
  reviews: tightened permissions and rate limiting, stricter input
  handling, and more accurate reporting and exports. All
  backward-compatible.

**Referrals, wallet & subscriptions**

- Accuracy and robustness improvements to the referrals and wallet systems
  and to subscription-provider handling, also caught in daily review.

**Single sign-on & payouts**

- Hardening of enterprise single sign-on and payout-provider setup.

**Gateway refunds**

- Gateway refunds are now processed more reliably and are idempotent, so a
  retried refund can't be issued twice.

## [1.7.1] - 2026-08-05

A performance, consistency, and hardening release that also lands major
new merchant-facing capabilities — subscriptions in the built-in storefront,
region-based product availability, and an opt-in preview of **AI Shopping**
(agentic commerce, off by default). The Spwig admin
gets faster and more visually consistent: a large amount of duplicated
and dead styling has been removed, and every app now draws from one
shared, token-driven design system — so buttons, badges, cards, colours
and dark mode look the same across the whole admin, with less to
download and parse. On the storefront, images move to AVIF with a
`<picture>` element and automatic fallback, and CSS and JavaScript
delivery is deduplicated and cache-busted through the asset manifest.
Alongside the polish, a broad sweep of correctness and robustness fixes
lands across cart, checkout, orders, accounts, wallet, and payments,
and the installer and first-boot path gain further safety. Upgrading runs
additive schema migrations plus automatic data back-fills (region
availability and digital-product stock) — no manual migration steps are
required. Changes to the public API are additive and backward-compatible —
new response fields (`image_sources`, `ships_to_region`) and a new
`POST /api/store/set-region/` endpoint — so existing integrations keep
working unchanged.

### Upgrade notes

- **Regenerate media to get AVIF for your existing images.** New uploads
  are converted to AVIF automatically, but images already in your library
  are not reprocessed on upgrade. To serve the new format across your
  catalogue, open **Media Library → Image Processing** and run
  **Regenerate All Product Thumbnails** — it now produces AVIF alongside
  WebP. Your store keeps working throughout: each image upgrades to AVIF
  once its renditions finish, and falls back to WebP or the original until
  then, so there is never a broken image.

### Added

- **Subscriptions in the built-in storefront.** Spwig's subscription
  engine and APIs already powered subscriptions on headless storefronts;
  the built-in storefront now sells them end to end. Product pages gain a
  "one-time vs. Subscribe & Save" selector with per-tier pricing, free
  trials, setup fees and cancellation terms (for simple, variable and
  digital products); the cart and checkout show the billing cadence; and
  customers view, pause, resume, cancel and update the payment method for
  their subscriptions from their account. The reusable payment method is
  captured at checkout through one provider-agnostic flow that works across
  every bundled gateway — Stripe, PayPal, Airwallex, Square and Revolut.
- Each recurring cycle now generates a paid order that flows through
  normal fulfilment, so physical subscriptions re-ship and digital ones
  re-grant access automatically every period, with renewal reminders,
  trial-ending, payment-failed (dunning) and cancellation emails sent
  throughout. Billing is handled uniformly for all gateways through
  Spwig's own engine, charging the first cycle at checkout and each
  renewal off-session from the saved payment method.
- **AI Shopping (agentic commerce) — opt-in preview.** Spwig stores can now be
  discovered, browsed, and — optionally — checked out by AI shopping assistants
  over open agentic-commerce protocols (UCP, plus ACP product feeds and a
  storefront MCP endpoint). It ships **off by default**: until a merchant turns
  it on under **Settings → AI Shopping**, the store exposes no agent surface at
  all. When enabled, the merchant controls which protocols are live, whether
  unverified agents may read (browse) versus check out, the store's public
  support/terms/privacy/returns details, and — per product — whether an item is
  visible to agents. Each store gets its own cryptographic agent identity
  (Ed25519 transport and ECDSA/AP2 signing keys published as a JWKS), a
  `.well-known` discovery document, and an emergency kill switch that halts all
  agent activity instantly. This is an early, experimental preview and is not
  enabled on upgrade.
- AVIF renditions are generated for media-library images and served
  through a `<picture>` element across the storefront — the product
  gallery main image and its swaps, and JavaScript-driven surfaces
  (mini-cart, quick view, recommendations) — with WebP/JPEG fallback
  for browsers that don't support AVIF.
- Storefront catalog API serializers gain an additive `image_sources`
  field exposing the available renditions; existing `image` fields are
  unchanged.
- **Region availability.** Merchants can restrict a product to — or exclude
  it from — chosen sales regions via a **Region availability** setting
  (all regions / only selected / all except selected). The storefront detects
  the shopper's region and, on a first visit to a non-default region, confirms
  it ("We've set your region to [X]") with a country picker; a region selector
  can also be placed in the header. Region-restricted products are shown marked
  "Does not ship to [country]" (with a filter) or hidden, per a Stock Display
  Settings option, and switching region follows the region's default currency
  on multi-currency stores. Additive headless/API support: `POST
  /api/store/set-region/`, a `ships_to_region` field on the catalog product
  API, and a `?ship_only` filter. (Server-side enforcement at checkout is a
  planned follow-up.)
- Variable products now show a variant price range (e.g. "$59.99 – $89.99",
  collapsing to a single price when all variants match) on listings and the
  product page, instead of the parent product's price.
- Merchants can now read the platform release notes (this changelog) directly
  from the admin upgrade page, so what's new in each version is visible in place
  when reviewing an update.
- The checkout-session API gains additive `amount_due` and `tendered_amount`
  fields, and web order placement now runs through a warn-only quote-drift check
  that flags a price/total mismatch before an order is created — groundwork
  shared with the AI Shopping checkout flow.

### Changed

**Admin interface**

- Every admin app now draws from one shared design system, so buttons,
  badges, cards, list rows, tabs and forms are consistent across the
  whole admin instead of each app styling its own.
- Removed a large amount of duplicated and dead admin styling and moved
  the rest onto shared design tokens — dark mode and colour are now
  driven centrally and identical everywhere, and there is less CSS to
  download and parse, so the admin feels snappier.
- Improved colour contrast to meet WCAG AA for status badges,
  indicators and buttons in both light and dark themes.

**Storefront delivery**

- Storefront widget CSS and page-builder element scripts now route
  through the asset manifest, so each asset loads once, is
  deduplicated across widgets, and is cache-busted on change.
- Only the `product_grid` layout variant actually in use is loaded,
  and product-card JavaScript plus the quick-view modal are skipped on
  pages that render no product cards — less CSS/JS on the wire.

### Fixed

**Installer, first boot, and packaging**

- Hardened the first-boot and re-run paths of the installer (v1.4.0):
  safer re-runs, SSL handling, and upload configuration.
- The pre-baked static manifest now self-heals when incomplete, so
  core assets always load on a fresh install; a post-seed
  post-condition asserts an active storefront theme.
- Bundled themes are restored to the preinstalled manifest, and the
  deploy step extracts the full installer package and publishes a
  versioned copy.

**Django 5.2 readiness**

- Updated the component static finders to Django 5.2's `find_all`
  signature, switched SSO JWT token claims and other paths to
  timezone-aware `now()`, and cleared the remaining low-risk
  deprecations.

**Cart & checkout**

- Pre-order and backorder products can now actually be bought. A product
  marked pre-order, or one with backorders enabled (at the product,
  category, or store level), was advertised as "Pre-Order"/"Backorder"
  but was in practice unbuyable once it hit zero stock: it was hidden
  from region listings, its product page showed a misleading "not
  available in your region" notice with no add-to-cart button, and any
  order that slipped through was rejected at placement. It is now
  purchasable end to end, and such an item is recorded on the order as
  awaiting stock so it can be fulfilled when stock arrives. A genuinely
  out-of-stock product with neither option stays unbuyable, and
  region-restriction rules are unchanged.
- Fixed a crash when a guest session key is missing, validated the
  step-4 delivery-window inputs before use, and corrected stock
  checks to account for variant-level stock rows.
- On-sale listings now exclude products without a usable sale price,
  mini-cart line totals include per-unit customization charges, and
  recommendation lists honour the requested item limit.
- Removed per-row database queries from the cart, cart-item, wishlist,
  and recently-viewed admin changelists and from product
  recommendations and per-line cart images — related data is now
  selected or prefetched in a single pass.

**Orders**

- Zero-amount money values format correctly instead of rendering raw;
  order tracking honours the stored estimated delivery date; and the
  refund relation is selected up front to avoid extra queries.
- Made order-note concatenation, `items_json` length checks, and the
  order timeline robust to empty and edge values, so cancelled and
  refunded orders no longer display as completed.
- Test-order generation now respects the store's currency and valid
  order statuses, its source distribution, and rejects an invalid
  `--days` argument; country-code lookups are case-insensitive.

**Payments**

- Gateway refunds that previously failed on a Money/Decimal comparison
  now process correctly, the capture row is locked during a refund to
  prevent over-refunding, and an embedded 3DS/SCA checkout crash is
  fixed.

**Catalog**

- Digital products are no longer stock-gated. A **Digital**-type product
  is delivered as a download or licence and has no physical stock, so it
  now stays available to buy instead of silently reading as "out of stock"
  and refusing to add to the cart — its inventory tracking stayed switched
  on with no way for the merchant to set a stock level. Booking and
  gift-card products already behaved this way; digital products now match.
  Existing digital products are corrected automatically on upgrade.
- Digital-product analytics no longer sums a non-existent field, so
  revenue totals are correct.
- On multi-currency stores, selecting a variant on the product page keeps the
  price in the shopper's currency instead of reverting to the base currency.

**Accounts**

- Password and password-reset validation now run against the target
  user, so per-user validators are enforced; failed-login counting
  uses a locked read to avoid races; and duplicate-account detection
  and export deduplication are case-insensitive.
- Onboarding-email cancellation, OAuth-credential read failures,
  wishlist-lookup failures, and cleanup-task failures are surfaced
  rather than silently swallowed.
- Corrected date-bucket boundaries in preference analytics (monthly
  and quarterly ranges), honoured explicitly requested groupings,
  tolerated multiple `SocialApp` rows in the social-login wizard, and
  preserved fractional days in subscription proration.

**Wallet**

- `WalletService.credit` and `debit` handle currency mismatches
  safely, negative pagination limits are rejected, and the wallet and
  transaction changelists render customer identity without a per-row
  lookup.

## [1.7.0] - 2026-07-21

The stored-value release. Gift cards become a first-class part of the
platform — sold on the storefront, delivered by email, spendable at
checkout and at the POS, and handled cleanly through refunds — now
modelled as true payment tenders rather than discounts. The customer
wallet graduates to spendable store credit, loyalty rewards pay out
into it, and the payment, refund, and reward paths gain substantial
hardening, auditability, and test coverage throughout.

### Added

- Gift card products are purchasable on the storefront: denomination
  picker (fixed, custom, or both), recipient email and name, gift
  message, and optional scheduled delivery up to a year ahead.
- Paid orders mint funded gift cards and email them to the recipient,
  on web and at the POS. Issuance is idempotent per order line and a
  reconciler repairs partial runs.
- Gift card balance page on the storefront, linked directly from the
  delivery email.
- Checkout tender panel: customers key a gift card code (or apply
  store credit when signed in) directly at checkout. Multiple tenders
  combine on one order, and a fully covered order completes without
  asking for a card.
- Customer wallet is spendable at checkout as store credit, with
  hold-based double-spend protection and a strict single-currency
  rule.
- Account pages: gift cards you've bought (masked codes) and your
  store credit balance with full transaction history.
- Loyalty fixed-value rewards credit spendable store credit the
  moment they're confirmed — exactly once, enforced at the database
  level. Percentage rewards issue a single-use voucher bound to the
  member.
- Tender-aware refunds: refunds allocate across the tenders that paid
  the order, value returns to the gift card before the gateway by
  default, and a refund to a deactivated or expired card mints a
  replacement addressed to the card's recipient.
- Automatic loyalty-point clawback and affiliate-commission reversal
  on fully refunded orders.
- Privacy erasure for customer accounts: an admin action anonymises
  the person in place while financial records survive for legal
  retention, with an explicit guard when store credit would be
  forfeited.
- Reconciliation commands verify wallet balances and gift card
  ledgers against their transaction history.
- The API contract (`api-schema.yml` / `api-schema.json`) is now
  versioned at the repository root, and CI fails any change that
  lets it drift from the code.

- Built-in **Spwig Test Gateway**: a fully local simulated payment
  provider (magic cards for success, decline, insufficient funds, 3-D
  Secure, and AVS failure, plus a webhook-delayed capture), with a strict
  validation mode that enforces the field requirements real gateways
  impose — customer email, name, ISO-3166 alpha-2 country, phone for
  physical orders, per-currency minimum amounts, and zero-decimal
  currency correctness. Bundled with the platform and auto-installed
  (active only in sandbox mode) so a fresh store can exercise checkout end
  to end before configuring a real provider.
- Payment providers can be bundled with the platform image and installed
  at first boot, the same path themes and utilities already use.
- Checkout collects a voucher / discount code in the payment section
  across every template, and the country is chosen from a shipping-country
  dropdown (ISO-2 codes) pre-filled from the visitor's detected country.
- Digital-only and booking-only carts skip the shipping address and
  shipping-method steps.
- Scoped API tokens: merchant-generated API tokens can now be granted
  access to specific admin APIs at a Read or Read & Write level,
  chosen from a grouped scope picker in the token admin, with a
  read-only summary of everything a token can reach. A token reaches
  only the APIs it holds a scope for, and one with no scopes cannot
  call any API. Tokens present a Bearer credential and always act
  within — never beyond — the permissions of the staff member who
  created them, and never with owner/superuser powers.
- Web traffic analytics API (`GET /api/admin/analytics/traffic/`):
  visitor overview, daily trends, top pages, geographic distribution,
  and referrers for a chosen period, now reachable by a scoped API
  token rather than only the staff-only analytics dashboard.
- **Agentic Commerce (AI Shopping).** Merchants can let AI shopping
  assistants discover their store and, when allowed, buy on a
  customer's behalf — built into the core, not bolted on via a plugin.
  **Off by default**; turning it on is a deliberate opt-in and every
  agent surface returns 404 until then.
  - Discovery + read-only catalogue over the Universal Commerce
    Protocol (`/.well-known/ucp`), with capabilities computed from live
    install state — a checkout is only advertised when a payment
    provider is actually connected.
  - Storefront MCP endpoint (`search_catalog` / `get_product`) as a
    transport over the same catalogue, matching the shape assistants
    already integrate against.
  - Agent authentication via HTTP Message Signatures (RFC 9421):
    verified signing keys resolved from the assistant's directory,
    trust-on-first-use with per-assistant spending caps, and a
    tamper-evident, append-only activity log for dispute evidence.
  - UCP checkout sessions that place a real, paid order through the
    same pricing, tax, shipping, and payment paths as the storefront —
    no parallel checkout. Agent orders are gateway-only and carry a
    checkout-time price lock.
  - AP2 checkout mandates: each agent-placed order is issued a
    merchant-signed attestation (SD-JWT) of exactly what was charged,
    verifiable against the store's published keys and retained as
    dispute evidence.
  - Optional ACP product feed for merchants who need it, projecting the
    same catalogue in ACP shape (off by default).
  - **AI Shopping** admin section: a plain-language readiness verdict
    ("assistants can buy from your store"), a per-product "visible to
    assistants" switch, an assistant registry with block / unblock, an
    emergency stop, and the activity record.

### Changed

- **Gift cards are payment tenders, not discounts.** A card now
  settles the full post-tax, post-shipping total and writes a proper
  payment record, replacing the earlier discount-style application
  that capped cards at the pre-tax subtotal. Customers get full use
  of their balance, merchant analytics keep tenders and discounts
  cleanly separate, and the tax base is unaffected by card usage.
  Historical order figures are preserved unchanged.
- Gift cards are single-currency instruments: a card is spendable
  against a cart in its own currency, matching the practice of every
  major issuer. Multi-currency stores issue cards per currency.
- Gift card purchases are tax-exempt by default, so card value is
  taxed once — when it's spent, not when it's loaded. Configurable
  per store; confirm the right treatment with your accountant.
- Refund processing is rebuilt on a single tender-aware allocator
  with per-tender capacity enforcement; the admin and mobile-app
  refund actions now drive the same engine end to end.
- POS gift card handling converges with web checkout on the unified
  tender path at payment time, superseding the cart-level
  application.
- The headless TypeScript SDK and React hooks move to 2.0.0 with
  breaking changes (tender endpoints, loyalty redemption by UUID);
  each package carries its own changelog.

- Storefront cart and checkout APIs now recognise signed-in customers
  via session authentication: a logged-in browser uses the account cart
  instead of a separate anonymous one, and a guest cart merges into the
  account on login.
- Express checkout reworked: email first and always editable, a
  single-column layout with the order summary above payment (collapsible
  on mobile), the default payment provider pre-selected with its form
  already mounted, provider switching applied on click, and a "Change
  payment method" link that collapses the list to the chosen gateway
  across all flows.
- Shipping method now auto-selects the default so the step is never a
  dead-end.
- Removed the Adyen payment integration.

### Fixed

- Percentage-based affiliate commissions now calculate from the
  correct order total.
- Loyalty discount-reward redemption is fully transactional: the
  member either receives their reward or keeps their points, with a
  clear message either way.
- Referral reward issuance is now consistent across all reward
  kinds.
- Single-use vouchers are enforced under concurrent checkouts — two
  simultaneous orders can no longer both apply the same code.
- Loyalty points and affiliate commission accrue on genuine
  merchandise spend: buying a gift card earns when the card is
  spent, not on the card purchase itself.
- Gift card delivery emails are classed as transactional, so they
  reach recipients regardless of marketing preferences.
- POS gift card sales charge the selected denomination and issue the
  card at the till, matching the web flow.
- API schema generation is now deterministic on a fresh database
  (exchange-rate endpoints previously documented their id parameter
  differently in clean-room builds).

- Checkout no longer errors (HTTP 500) when a cart mixes currencies;
  cart lines carry an immutable price anchor so repeated currency switches
  can't accumulate rounding drift.
- Vouchers and gift cards are redeemable only in the currency they were
  issued in.
- Applying a voucher after the payment form has mounted reprices the
  order instead of charging the pre-voucher total, and the order total can
  no longer diverge from the amount charged.
- Declined cards keep the payment form in place with an inline reason and
  allow an immediate retry rather than tearing the form down.
- Fixed a rendering crash on numeric shipping-method identifiers that left
  the payment step spinning, and multi-line template comments leaking into
  rendered pages.
- Shipping and billing forms require and store a delivery phone number
  (carriers need a contact), and a recipient name is captured for
  digital-only orders.
- Guest carts no longer 500 under the concurrent first-request race on a
  brand-new session, and store credit is hidden when there is no spendable
  balance.
- Bundle component products are no longer taxed twice: tax is charged on
  the bundle price the customer actually pays, not on that price plus the
  components' own prices.
- Cart mutations from non-browser (headless) clients now refresh the
  checkout totals, so a removed item can no longer be charged for.

### Security

- Dependency refresh, each bump validated by the full test suite:
  Django 5.1.7 and Pillow 12.1.1 (security releases), plus boto3,
  cryptography, and django-storages patch updates.
- All stored-value code generation uses cryptographically secure
  randomness through one shared generator.
- Gift card balance lookups are throttled and return a uniform
  response for unknown codes.
- Loyalty reward vouchers are bound to the redeeming customer.
- Wallet spending requires an existing active wallet, and concurrent
  checkout holds are enforced under row locks.

- CSRF is now enforced for session-authenticated storefront API
  requests.
- The simulated test gateway is deactivated automatically when a
  production licence is activated and is never offered at checkout outside
  sandbox mode; bundled component packages are checksum-verified before
  installation.
- Agentic Commerce ships hardened against its own threat model
  (independent cryptographic and security review): agent key-directory
  fetches are guarded against server-side request forgery, checkout is
  protected against concurrent double-charge and check-to-charge price
  drift, agent activity is signature-verified and rate-limited, and a
  merchant's signing private keys are never exposed to any UI or API.
- API tokens are least-privilege by default: every admin API is
  denied unless the token holds a matching scope, write operations
  require a Read & Write scope, and a token can never exceed its
  creator's role or act as a superuser. Access is fail-closed — a new
  endpoint is unreachable by tokens until it is explicitly mapped.
- The published API contract (`api-schema.yml` / `api-schema.json`)
  now reflects only the merchant-install surface; hosted-service
  endpoints that never run on a merchant install are no longer
  included.

### Tests

- New integration suites cover the full stored-value arc: tender
  authorization and capture, split-tender checkout, refund
  allocation, issuance idempotency, loyalty payout routing, wallet
  reconciliation invariants, and the storefront gift card pages.
  Money-movement guards are mutation-verified — the suite fails when
  a guard is removed, not only when the happy path breaks.
- Scoped API token coverage: authentication binding and fall-through
  to other credentials, fail-closed scope enforcement across every
  admin API route, the read-versus-write method mapping, the
  non-superuser cap, and the new traffic analytics endpoint.

## [1.6.0] - 2026-07-14

A quality-hardening release. Continuous integration now enforces
formatting, linting, and typing across the codebase, and a batch of
targeted stability improvements ship alongside.

### Fixed

- Address updates on the customer profile no longer surface an error
  under specific data shapes.
- POS manager admin now filters on the correct hashed credential.
- Product admin search restored on catalogs that store the
  description field outside the primary record.
- Order statistics computation is now robust against multi-currency
  amounts.
- Email unsubscribe footer no longer duplicates when the sending
  template already contains one.
- Affiliate program email templates are now discoverable through the
  admin template registry.
- Smart-defaults service correctly resolves order fields on the
  current schema.
- Guest activation and email-unsubscribe redirects now resolve to
  the storefront home.
- Site settings change form: four inline style attributes moved to
  CSS, restoring strict-CSP compliance.
- Page-builder structure view now stays in sync when the wrapper is
  clicked.
- Broader import correctness across page builder, catalog, email
  system, and orders admin code paths.

### Changed

- Ruff format and prettier are now the enforced source-formatting
  standards; CI blocks on any drift.
- ESLint runs codebase-wide with strict enforcement and blocks CI
  on regressions.
- Contributors get instant local feedback via a `.pre-commit-config.yaml`
  in the repo — `pre-commit install` once, then formatting and
  linting apply on every commit.
- Unused import cleanup across the codebase reduces cognitive load
  during code review and speeds up cold Django startup marginally.

### Tests

- Substantially expanded integration test coverage — new suites for
  preferences, custom fields, referrals, shipping, orders returns,
  and admin push notifications. Existing suites brought in line with
  the current models and APIs.
- End-to-end (Playwright) tests now run in a dedicated CI track,
  isolated from the unit / integration cluster so fixture bleed
  can't cross-contaminate.
- A dedicated CI step exercises 13 audited app-level test suites in
  addition to the main test run.

### Contributors

- DCO enforcement continues (`git commit -s` required); nothing new
  here, mentioned for context.
- New in-repo `CONTRIBUTING.md` note flagging that
  `ruff --unsafe-fixes` output needs manual review before merge.

## [1.5.9] - 2026-07-12

### Fixed

- **Storefront add-to-cart threw a 500 on every click.** The refactored
  `frontend-utils.js` delegated `showNotification()` to
  `AdminModal.toast()`, but `AdminModal` only loads in the admin bundle
  — so every storefront success/error notification threw
  `ReferenceError`. Restored the inline DOM toast (the `.toast` /
  `.toast--{type}` styles already live in `frontend-base.css`).
- **Guest wishlist state hit `WishlistViewSet.product_ids` and got
  401.** The endpoint required authentication, but `product-card.js`
  hits it on every storefront page — including for guests — to paint
  heart-button state. Gated the action with `AllowAny` and
  short-circuit to `{'wishlisted': {}}` for unauthenticated requests,
  so guests no longer see a 401 spinning on every page load.
- **Admin help search endpoint returned 500 for any query.** The
  search endpoint stopped tolerating unquoted numeric YAML in help
  frontmatter — the price-charming topic listed `9.99` as an unquoted
  keyword, which parsed as float and crashed
  `[k.lower() for k in topic.keywords]` under
  `/api/core/help/topics/search/`. Coerced keyword iteration to `str`
  at read time in both the classic search action and the
  semantic-search chunker; the runtime fix protects deployments that
  already have the bad float persisted, and the next `sync_help` on
  restart rewrites the row from the corrected markdown.
- **Admin-only toast leaked into storefront context.** Related to the
  first fix — the notification helper is now correctly isolated per
  surface.

### Added

- **Merchant-facing help content backfilled** for surfaces that
  shipped in recent releases without corresponding help topics:
  - Voucher CSV/XLSX import wizard (from 1.5.5)
  - Hosted-services free tier — admin dashboard tile, quota banner,
    over-limit fallback behaviour
  - POS-related topics that were still pointing at the removed
    upgrade page (1.5.8)
- **Hourly cleanup of expired POS parked carts.** The
  `cleanup_expired_parked_carts` task existed in `pos_app/tasks.py`
  but was never in `CELERY_BEAT_SCHEDULE`, so expired parked carts
  accumulated indefinitely. Now runs hourly at `:15` with a 55-minute
  expiry. Expired carts (default TTL `now() + 24h`, `restored_at IS
  NULL`) are swept within an hour of their expiration. **Requires
  celery-beat restart to pick up the new schedule** — the
  installer / upgrader handles this automatically; source-form
  operators may need to `docker compose restart celery_beat`.

## [1.5.8] - 2026-07-11

### Changed

- **Point-of-sale is now included in every edition.** POS was previously a
  paid module gated at runtime by a signed licence entitlement — Community
  installs saw an upgrade CTA in place of the POS admin, API endpoints
  returned 403, and a daily beat task validated a POS licence key against
  the update server. Starting with this release, POS is a first-class part
  of the platform for every merchant. Spwig's commercial offering moves
  entirely to Spwig-operated infrastructure — hosting on `*.myspwig.com`,
  higher hosted-service tier limits (GeoIP, geocoder, push), the hosted
  email gateway, and priority support. No merchant action required.
  Community merchants clicking the "POS is a Pro feature" CTA — the CTA is
  gone, POS just works. Pro/Enterprise merchants: nothing changes for you,
  POS keeps working as before.

### Removed

- `pos_app/community_gate.py` middleware + upgrade view.
- `templates/pos/upgrade_required.html` upgrade splash template.
- Community-gate middleware registration in `core/settings.py`.
- Daily `validate-pos-license` Celery beat schedule.
- `pos_upgrade_required_view` URL registration in `core/urls.py`.
- `and not is_community_edition` guard on the POS admin menu.

### Simplified

- `pos_app/license.py` reduced to no-op shims. `pos_license_is_valid()`
  always returns `True`; `get_pos_license_status`, `activate_pos_license`,
  and `clear_pos_license_cache` keep their old signatures so any admin UI
  or older client that calls them still works.

### Fixed

- Re-signed `core/data/community_licence.json` with `pos_module: true` in
  the entitlements block.

### Documentation

- README editions table + features grid updated (POS row folded into
  "Point-of-sale terminal, page builder, themes | ✓ | ✓ | ✓"; "(Pro+)"
  tag removed).
- 16 translated READMEs updated with the same structural changes.
- `CLAUDE.md` editions section rewritten to reflect the new positioning.

## [1.5.7] - 2026-07-05

### Fixed

- **Installed provider component versions didn't take effect until a container
  restart** — Installing a new version of a payment / shipping / email / any
  integration component wrote the new files to disk and the registry logged
  "Loaded provider" as if the reload succeeded, but the running workers kept
  executing the previous version's code. Merchants had to `docker restart`
  the shop to actually apply the fix they'd just installed. Root cause was in
  the module loader: after re-importing the component's package, Python's
  import machinery kept the previous version's submodules cached in
  `sys.modules`. When the package's `__init__.py` did `from .provider import X`,
  Python returned the stale submodule and the registry bound the old class.
  The loader now purges the whole package subtree from `sys.modules` before
  re-import, so the new code takes effect on the next request. Fix lives in
  the shared `component_updates.integration_paths.import_component_module`
  helper; the payment, shipping, and POS terminal registries now delegate to
  it so all provider types share the fix.

---

## [1.5.6] - 2026-06-30

### Fixed

- **Embedded card payments (Stripe PaymentElement, Adyen Components, etc.)
  crashed with a database error at checkout** — Headless storefronts that
  use a provider's embedded card UI (rather than a redirect to a hosted
  payment page) call `POST /api/payments/intents/` to set up the payment.
  Providers correctly return no `checkout_url` for the embedded path —
  there is no hosted page to redirect to. The orchestrator was persisting
  that explicit absence as `null` into a non-nullable column, producing a
  500 the moment the customer hit "Pay". Storefronts using
  redirect-based flows (Stripe Checkout hosted, PayPal, etc.) were
  unaffected. Now coalesced to an empty string for `checkout_url`,
  `client_secret`, `provider_intent_id`, `action_type`, and `action_url`
  — defensive against any provider that returns explicit `None`.

---

## [1.5.5] - 2026-06-28

### Added

- `applied_gift_cards` and `gift_card_discount_amount` on the cart API response,
  so headless storefronts can render gift-card chips and persist them across
  page reloads without re-calling the apply endpoint.
- `publishable_key` on the payment provider API response. Headless storefronts
  can now initialise Stripe (and Revolut) from the merchant's stored
  credentials at runtime instead of baking the key into the build. Server-side-only
  providers (Airwallex, PayPal, Square) return `null`.

## [1.5.4] - 2026-06-27

### Added

- **Voucher CSV/XLSX import wizard** — Merchants can now bulk-load voucher codes from a CSV or Excel file via a new two-step wizard on the Voucher Codes admin. Pick the discount settings once for the whole batch, map the file's columns to voucher fields (auto-detected for common header names like "Code", "Voucher Code", "Member ID"), and choose what to do about duplicates: skip them, overwrite their settings, or fail the import. Hard caps of 5 MB and 5 000 rows per batch keep the experience snappy. Motivated by loyalty programme partners who send monthly Excel files of pre-generated birthday codes
- **Voucher export to XLSX** — A new "Export to XLSX" action alongside the existing CSV export. Both formats now produce the same round-trip-compatible column shape, so you can export, edit in a spreadsheet, and re-import without losing fields

### Fixed

- **Payment provider configuration could leave merchants stranded** — Two related traps tripped on a fresh Stripe install today. First, the connection wizard saved the provider account but never synced its payment methods, so checkout silently returned no providers ("Loading payment options…" forever on the storefront). The wizard now syncs methods automatically the moment the account is saved; failures surface as a clear warning with a link to the manual sync action. Second, if a provider's installed files vanished (e.g. after a Docker volume reset) the registry row hung around as an "installed but invisible" ghost — selecting "Install" would short-circuit on the orphan row. The install endpoint now detects missing files and re-downloads, and the provider wizard shows a "Reinstall" button next to any provider whose package is missing
- **Selecting Stripe (or any provider by slug) returned a 500 at checkout** — The checkout payment-method endpoint crashed with a database error whenever a customer picked a provider by slug. Customers couldn't progress past the payment step. Now resolves correctly
- **No payment providers appeared at checkout if shipping countries hadn't been configured** — The shipping zone admin lets merchants declare delivery regions, but the platform was also reading a separate (unsurfaced) "shipping countries" table to decide which payment providers a customer could see. Saving a shipping zone now keeps both in sync automatically, so merchants only need to think about zones. Existing zones are reconciled on upgrade
- **Payment method sync command misreported success** — `manage.py sync_payment_methods` synced methods correctly but the summary line at the end said "Successfully synced: 0, Failed: 1" due to a cosmetic counter bug. The summary now matches reality

## [1.5.3] - 2026-06-27

### Fixed

- **Affiliate portal had no obvious way for existing affiliates to log in** — Returning affiliates landing on the affiliate portal page only saw a small login icon in the navigation. The hero and CTA buttons branched on three states and the fall-through case (logged-in non-affiliate visitors, e.g. a storefront admin who was inspecting the portal) showed no action button at all. The portal now always shows an "Affiliate Login" button alongside the registration CTA for anyone who isn't already an affiliate, taking the visitor straight to their dashboard after sign-in

## [1.5.2] - 2026-06-27

### Fixed

- **Discounted products were added to the cart at full price** — Products on sale via a percentage discount, fixed amount off, or fixed sale price would show the discount on the product page, but the cart and checkout charged the original price. Items added to the cart now correctly use the sale price, the cart subtotal reflects the discount, and the `savings` line on each item shows how much the customer is saving. Variants that inherit pricing from the parent product also benefit from product-level sales

## [1.5.1] - 2026-06-01

### Fixed

- **Cart and checkout responses cached by Cloudflare** — Storefronts behind Cloudflare APO could see stale cart data: reducing a quantity worked on the server but the UI immediately reverted to the previous value because the next read came back from Cloudflare's edge cache. Cart, checkout, account, and other per-visitor API endpoints now send strict `Cache-Control: private, no-store` headers so no shared cache will store the response. Customers will see immediate, accurate updates after every change
- **Mini-cart items missing product name and image on headless storefronts** — Items appeared as bare quantity/price rows with no name, no image, and no working remove button. The platform's cart API was returning product details nested under a `product` object, but the headless SDK reads them as flat fields. Cart items now expose `product_name`, `product_slug`, `product_image`, `variant_name`, `sku`, and `currency` alongside the existing nested structure, restoring the mini-cart's expected rendering

## [1.5.0] - 2026-06-01

### Fixed

- **Mini cart not updating after add-to-cart on headless storefronts** — Adding a product on a headless storefront (e.g. via the Spwig React SDK) could show the "added to bag" message but leave the mini cart and cart page empty. The underlying issue was that the platform could accumulate duplicate cart rows for the same anonymous visitor — silently created by concurrent page loads, currency middleware, or checkout sync — and subsequent reads would return whichever empty cart PostgreSQL handed back first. Items were never lost on the server, but customers couldn't see them. Now the database enforces one cart per anonymous session, and any pre-existing duplicates are merged automatically on the next visit

### Housekeeping

- **Cart database migration** — A one-off `cart/migrations/0006_consolidate_duplicate_carts.py` consolidates any historical duplicate carts on existing installations before the new constraint is added. No merchant action required — runs automatically on the next deploy

## [1.4.4] - 2026-05-12

### Improved

- **Checkout response shape** — The checkout session endpoint now wraps responses in a consistent `{success, session}` envelope, matching the rest of the headless SDK contract
- **Shipping method details at checkout** — Customers now see description, method type, delivery time estimates, and an icon for each shipping option, not just the name and price
- **Payment provider selection flexibility** — Headless storefronts can now identify a payment provider by either its UUID or its slug (e.g. `stripe`, `paypal`), making integration simpler

### Fixed

- **Shipping promotions ignored in final checkout total** — Free shipping thresholds and percentage discounts were correctly evaluated but the final shipping cost shown to the customer used the base method price. Promotions are now applied to the total
- **Billing address validation** — Billing address submission now properly validates required fields and accepts blank values for optional fields (company, address line 2, state, phone), matching the shipping address behaviour
- **Shipping method auto-restore at checkout** — When returning to a checkout session, the previously-selected shipping method is now correctly restored

### Housekeeping

- **Removed debug output** — Stray `print()` statements were removed from the payment provider serializer

## [1.4.3] - 2026-05-11

### Fixed

- **Checkout failed for city-state addresses** — Submitting a shipping address with an empty state field (common for city-states like Singapore, Monaco) returned a 400 error. The platform now accepts blank state values, matching how other optional address fields already behaved

## [1.4.2] - 2026-05-11

### Fixed

- **Checkout crash when state field omitted** — Submitting a shipping address without a state field at all (rather than as a blank string) caused an internal error. The state field is now treated as truly optional

## [1.4.1] - 2026-05-11

### Fixed

- **Pickup location API broken** — The pickup location API returned a 500 error due to a mismatch between the serializer and the underlying Location model fields. Merchants using local pickup as a fulfilment option can now retrieve their pickup locations correctly

## [1.4.0] - 2026-05-04

### Changed

- **Shipping Rules renamed to Shipping Promotions** — The "Shipping Rules" system has been renamed to "Shipping Promotions" throughout the platform to better reflect their purpose. Promotions modify shipping costs (free shipping, discounts, overrides) while Shipping Methods define the actual delivery options. All admin pages, wizards, and help content have been updated
- **Shipping Method types simplified** — Removed redundant method types `free_shipping` (use flat rate with $0 cost), `weight_based`, and `price_based` (use table rate instead). This reduces confusion when setting up shipping
- **Admin sidebar reorganised** — Shipping configuration (Methods, Zones, Promotions, Rate Tables) and Fulfillment operations (Shipments, Providers) are now in separate sidebar groups for clearer navigation

### Improved

- **Shipping cost calculation** — Checkout now correctly applies shipping promotions to the shipping cost. Previously, promotions were evaluated but the final cost sent to the customer used the base method cost only
- **Shipping Method admin** — The method edit page now shows an inline rate table editor and an active promotions tab, giving merchants a complete view of how a method is configured without navigating away
- **Shipping Promotion visibility control** — Promotions can now control whether a shipping method is shown or hidden at checkout (e.g., hide express shipping for orders under $50)

### Fixed

- **Promotion wizard step 5 crash** — The review step of the promotion creation wizard no longer fails with a 500 error when displaying the promotion type summary

### Housekeeping

- **Removed redundant eligibility fields** — `min_order_value`, `max_order_value`, `min_weight`, and `max_weight` have been removed from Shipping Methods. These conditions now live exclusively on Shipping Promotions, eliminating the confusion of having eligibility rules in two places
- **Pending migrations** — Included migrations for component_updates, customizable_product, domain_ssl, email_system, enterprise_sso, and payment_providers

## [1.3.11] - 2026-05-02

### Improved

- **Headless Frontend Compatibility** — Headless storefronts running on the same domain as the Spwig backend now work seamlessly. Previously, API write operations (add to cart, checkout, form submissions, etc.) could fail with a 403 error when the browser had an active admin session. This affected all merchants using a custom frontend hosted on the same domain as their store
- **Category API Pagination** — The category tree API now supports fetching the complete category hierarchy in a single request, making it easier for headless storefronts to build navigation menus without multiple paginated calls

### Fixed

- **Admin Currency Display** — The admin product editor now correctly shows each product's stored currency rather than always defaulting to the site currency. Products imported with a different currency (e.g. SGD) no longer silently display as the site default until saved
- **Media Library Scroll** — Clearing a search in the media library no longer breaks infinite scroll, requiring a page reload to browse further
- **Promotion Wizard** — The promotion creation wizard no longer fails to save in certain stacking configurations
- **Theme Activation** — Fixed a symlink issue that could prevent newly activated themes from taking effect immediately

### Housekeeping

- **Theme CSS Variables** — Replaced hardcoded color values across page builder CSS with theme token variables for consistent theming

## [1.3.10] - 2026-04-11

### Added

- **Guest Share Tracking** — Anonymous visitors (not logged in) can now contribute to your social share analytics. Previously, only logged-in customers' share clicks were recorded, which excluded the majority of real storefront traffic. Your admin dashboard will now show a more complete picture of which products, categories, and blog posts are being shared
- **Search Click Attribution for Headless Stores** — Headless and custom storefronts can now properly attribute search result clicks back to the originating search query. This enables click-through-rate analytics in the admin dashboard for any merchant running a custom frontend on top of the Spwig API

### Improved

- **Search Content Type Handling** — Admin search click tracking now accepts simpler content type names (e.g., `product` instead of `catalog.product`), making it easier to integrate third-party storefronts with search analytics
- **Search Content Type Determinism** — When installations have third-party provider packages that register models with the same name as Spwig's built-in models, search click tracking now consistently resolves to the correct first-party model every time
- **Share Target Validation** — Social share tracking now verifies that the referenced product, category, or blog post actually exists before recording the share, preventing dangling entries in your analytics from typos or stale frontend code

### Fixed

- **Search Analytics Spam Protection** — Search query tracking now correctly rejects queries below the configured minimum length, preventing analytics pollution from accidental short-query spam
- **Unnecessary Session Creation** — When search query tracking is disabled in your settings, the platform no longer creates unneeded visitor session records as a side effect of search requests

### Security

- **Content Type Whitelist for Share Tracking** — Both the existing authenticated share tracking endpoint and the new anonymous endpoint now strictly limit share events to public storefront content (products, categories, brands, collections, blog posts, pages). This prevents abuse attempts to create share records against internal models like users or admin records
- **Strict Rate Limiting for Guest Share Tracking** — The new anonymous share tracking endpoint is rate-limited to 20 requests per hour per IP address, substantially stricter than the 50/hour limit for authenticated users, to prevent spam and database pollution from guest-level access

---

## [1.3.9] - 2026-04-09

### Fixed

- **Store Currency Not Applied to New Records** — Fixed an issue where all price fields defaulted to USD regardless of the merchant's configured default currency. Merchants who set their store currency to EUR, GBP, SGD, or any other currency will now see it correctly applied when creating new products, orders, and other records through the admin or import wizards
- **Import Wizard Currency** — WooCommerce, Shopify, and Magento import wizards now use the merchant's configured store currency as the fallback instead of hardcoding USD when the source platform doesn't specify a currency
- **Admin Currency Dropdown Default** — When creating new products, vouchers, shipping rules, and other items in the admin, the currency dropdown now defaults to the merchant's store currency instead of USD

### Added

- **Bulk Currency Update Command** — New `manage.py fix_currency_defaults` management command allows merchants to bulk-update existing records from one currency to another. Includes `--dry-run` mode to preview changes before applying them
- **Currency Change Warning** — Changing the default currency in Site Settings now logs a warning with instructions for updating existing records, helping merchants avoid mixed-currency data

---

## [1.3.8] - 2026-04-09

### Added

- **Category API Translations** — The category detail API now returns translated content (name, description, meta title, meta description) based on the visitor's language, matching the existing product detail translation behaviour. Headless storefronts and third-party integrations receive fully translated category data without additional work
- **Configurator Translations** — Product configurator slot names, descriptions, and preset names are now returned in the visitor's language via the storefront API. Merchants who have translated their configurator content will see it served automatically
- **Multi-Subscription Account Portal** — Merchants with multiple subscriptions (e.g., agencies) can now manage each subscription independently from their account dashboard, including separate billing history, payment methods, and license details

### Improved

- **Translation Language Fallback** — All translation logic now falls back to the merchant's configured default store language instead of assuming English. Merchants operating in non-English primary languages will see correct content when a visitor's preferred language has no translation available
- **Product Description API Reliability** — Products with descriptions entered in the admin but not yet processed by the Translation Service now correctly return their descriptions via the catalog API instead of empty strings
- **Email Language Accuracy** — Digital product delivery emails, back-in-stock notifications, and payment error alerts now respect the merchant's default language and customer language preferences instead of defaulting to English
- **Accept-Language Header Parsing** — API requests with quality-weighted Accept-Language headers (e.g., `en;q=0.5,fr;q=0.9`) now correctly select the highest-priority language instead of always using the first entry
- **Blog Category SEO Translations** — Blog category detail API responses now include translated meta titles and meta descriptions when available, improving SEO for multi-language blogs

### Fixed

- **Category Hierarchy After Import** — Fixed an issue where parent categories could become invisible after a WooCommerce, Magento, or CSV import, causing child categories to appear as orphans in the storefront navigation
- **Migration Preview Errors** — Fixed WooCommerce import preview crashing when product data used different field names than expected

---

## [1.3.7] - 2026-04-01

### Added

- **Custom Domain Support** (Hosted) — Hosted merchants can now connect their own domain name to their store. Available in the setup wizard and under Domain Settings in the admin. Includes guided DNS setup with ownership verification, automatic SSL provisioning via Cloudflare, and the ability to switch back to the default subdomain at any time
- **Hosted Upgrade Scheduling** — Hosted merchants can now view available platform updates and schedule upgrades from the admin dashboard, with real-time progress tracking
- **Company Field on License Checkout** — Self-hosted license purchase form now collects company name

### Improved

- **Payment Method Configuration** — Payment methods are now configured independently from shipping countries, giving merchants full global control over which payment methods are available in each country regardless of whether they ship there
- **SSL Configuration** (Hosted) — Hosted stores no longer show the "SSL not configured" warning in the admin dashboard. SSL is automatically configured as managed externally during store setup
- **Faster Deployments** — New incremental static file collection reduces container startup time from 3-5 minutes to under 10 seconds for hosted instances

---

## [1.3.6] - 2026-03-31

### Added

- **Per-Country Payment Methods** — Payment providers now support configuring which payment methods are available in each country, giving merchants fine-grained control over checkout options by region
- **Hosted Auto-Activation** — New hosted store instances now activate automatically on first boot, removing the manual setup step for merchants

### Improved

- **Payment Provider Management** — The provider toggle button on the payment providers list now works correctly. The provider edit page includes a "Configure Payment Methods" card with sync, enable-all, and disable-all controls
- **Hosted Provisioning Reliability** — Checkout and provisioning pipeline hardened with automatic retries, better error handling, and email notifications if provisioning fails
- **System Upgrade Reconnection** — Fixed an issue where the upgrade progress page would not reconnect after a system restart, leaving merchants stuck on "reconnecting" indefinitely

### Fixed

- **Security Hardening** — Domain allowlist on return URLs prevents open redirects. Credential decryption now fails fast on errors instead of silently falling through. Locale detection supports all language codes including regional variants like zh-hans

---

## [1.3.5] - 2026-03-30

### Improved

- **Admin List Filters** — Fixed an issue where admin list filters were unresponsive across multiple sections of the admin panel. Filters now work correctly in all supported languages
- **Payment Provider Setup** — The payment provider configuration page now displays your webhook endpoint URL (with one-click copy), shows whether the account is in test or live mode, and provides direct links to provider signup and credentials management
- **Help Content** — Expanded and refreshed help documentation with updated translations across all 17 supported languages
- **Email Template Translations** — Wording and grammar refinements across hosted and developer email templates in all supported languages

---

## [1.3.4] - 2026-03-26

### Added

- **Page-Level Visitor Analytics** — Per-URL tracking with a dedicated admin dashboard showing page views, unique visitors, and trends for individual pages
- **Blog Translation Support** — Blog posts, categories, and tags can now be translated via the Translation Service API
- **13 New Help Topics** — Comprehensive documentation added for 3D Configurator, Bookable Products, License Key Management, Price Charming, Product Attributes, Product Brands, Product Collections, Product Reviews, Product Tags, Sales Regions, Stock Notifications, API Tokens, and Payment Transactions — all available in 17 languages

### Improved

- **Company Name on License** — License status page now shows the company name alongside the owner for business accounts
- **Platform Upgrade Resilience** — Upgrade UI now handles container recreation gracefully, maintaining progress visibility during restarts
- **Safari Admin Layout** — Fixed layout gap caused by 100vw-based width calculations in Safari
- **Help Content** — Updated documentation for product management, orders, accounts, loyalty, store settings, customer analytics, and more
- **Email Template Translations** — Wording and grammar refinements across all hosted and developer email templates in 17 languages

---

## [1.3.3] - 2026-03-23

### Added

- **Configurable Device Limit** — Merchants can set the maximum number of trusted devices per staff user from Site Settings (Security tab)
- **Staff Profile** — Staff users can view their profile, manage trusted devices, and revoke sessions from the admin header menu

### Improved

- **Hotfix System** — Hotfix apply now shows a full progress modal with live step tracking, log output, and restart warning. Post-install verification runs automatically after applying hotfixes, with automatic rollback if verification fails
- **Admin Notification Badges** — Badge counts now cover 7 additional merchant-actionable items; badges use error color tokens for better visibility

---

## [1.3.2] - 2026-03-23

### Added

- **Hosted Subscription Management** — Customers with hosted stores can manage their subscription from the account dashboard: view plan details, change billing interval, update payment method, cancel, undo cancellation, and reactivate
- **Hosted Store Email Notifications** — Full lifecycle email coverage including subscription confirmation, payment receipts, payment failure alerts, cancellation/reactivation confirmations, suspension warnings, onboarding drip series (day 3, 7, 14), and more — all in 17 languages
- **Hourly Sales Analytics** — Per-hour revenue breakdown for granular sales insights
- **Product Sales Tracking** — Products now track total sales count, and customer metrics are updated on order payment
- **Wishlist API Documentation** — OpenAPI schema docs for the wishlist product-ids endpoint

### Improved

- **Admin Messages** — Messages now support sorting, filtering, and per-user read tracking
- **Country & Currency Defaults** — Store uses merchant-configured country and currency defaults instead of hardcoded US/USD fallbacks
- **Store Name Suggestions** — When a hosted store name is unavailable, the system suggests up to 5 alternative names using suffix, prefix, and numbered variants
- **Email Template Translations** — Wording and grammar improvements across 17 languages for existing email templates

---

## [1.3.1] - 2026-03-21

### Added

- **Message Threading** — Customer messages now support multi-turn conversations. Merchants and customers can exchange multiple replies within the same message thread, making it easier to follow and resolve enquiries
- **Email Template Translations in Language Packs** — Language packs now include translated email templates, so installing a language pack automatically translates all system emails (order confirmations, shipping notifications, etc.) into that language

### Improved

- **Magento Migration** — Improved image import with deduplication, WebP generation, and thumbnail presets. Added automatic rewriting of old-store content links, better error handling, and SSL verification support
- **Hotfix System** — Hotfixes are now independent patches applied in sequence, ensuring no fixes are missed when multiple hotfixes are available. The admin interface shows individual hotfix details with a single "Apply All" action
- **Faster Static File Collection** — Smart file finders skip unnecessary files during static collection, reducing the number of files processed by 45%
- **Platform Updates** — Update progress modal now includes a close button on failure, and the update process has been streamlined

### Fixed

- Magento migration connection test error when validating credentials
- Platform update modal getting stuck open on failure or rollback
- Analytics API response consistency improvements

---

## [1.3.0] - 2026-03-20

### Added

- **Magento 2 Migration** — Migrate products, categories, customers, orders, reviews, and coupons from Magento 2 / Adobe Commerce stores via the REST API, with a guided connection wizard and data preview
- **Product Tags** — Lightweight tagging system for product organization and filtering, distinct from collections
- **Scheduled Emails** — Queue emails for delayed delivery, enabling workflows like onboarding tips sent 24 hours after store setup
- **Language Packs** — Install additional admin languages beyond the built-in 16 via the Spwig marketplace
- **Spwig-to-Spwig Sync** — Transfer settings, themes, and configuration between Spwig installations using sync tokens
- **Spwig Hosted Mail Provider** — Built-in hosted email provider with instance provisioning
- **Hosted Solution Emails** — Provisioning lifecycle emails (store ready, onboarding tips, failure notifications)
- **Mobile App API** — Staff management and invitations, role-based permissions, inventory intelligence with low stock alerts and reorder suggestions, bulk order and product operations, PDF document generation (invoices, packing slips, pick lists), branding settings, and advanced analytics with CSV/Excel export
- **Inventory Settings** — Configurable backorder defaults, reorder lead days, safety stock multiplier, velocity tracking window, and low stock alert frequency
- **Email Delivery Mode Controls** — Merchants can configure email delivery behaviour

### Improved

- **Faster container startup** — Static files are now pre-baked at Docker build time, eliminating a 3–5 minute collectstatic step on every container start
- **Theme management performance** — Page load optimized from ~8s to under 1s
- Reorganized admin sidebar with dedicated Design group and improved navigation
- Modernized sync token management page with sidebar link
- Hosting type and subscription status tracking in the license system
- Developer license discoverability with installation guide
- Updated translations across all 16 admin languages

### Fixed

- Maintenance mode toggle bypasses SiteSettings validation to prevent lock-out
- Upgrade process resilience: maintenance fallback, validation bypass, and UI hardening
- CSP violations in sync templates

---

## [1.2.0] - 2026-03-18

### Added

- **Wallet & Store Credit** - Store credit system with a full transaction ledger
  - Support for credits, debits, refunds, adjustments, and reversals
  - Integrated with the referrals reward system as a payout method
  - Admin interface for wallet management and transaction history
- **Translation Provider Marketplace** - Browse and install translation providers from the Spwig marketplace
  - Provider setup wizard with built-in testing and webhook support
- **Blog Template System** - Choose from multiple blog layouts with admin configuration
  - Theme-aware rich text editing
- **Return Request & Order Email Notifications**
  - Return request notification workflow for merchants and customers
  - Order status update emails (shipped, delivered, cancelled, refunded)
  - Order note and cancellation customer email notifications
  - Blog subscriber verification emails
  - Gift card delivery and back-in-stock notification emails
- **Mobile App API Endpoints**
  - Daily stats analytics endpoint for dashboard charts
  - Staff password reset and SSO mobile authentication
- **Provider Version History** - View changelogs across all provider browse pages (email, shipping, payment, SMS, translation)
- **iOS Universal Links** - Support for apple-app-site-association and security.txt
- **Staff Maintenance Banner** - Staff-only maintenance mode banner on storefront
- **Migration Enhancements** - CSV import pipeline, category mapping, staged item retry, report downloads
- **Loyalty Enhancements** - CSV export, rule duplication, tiering engine, badges, points history, campaign builder
- **Page Builder Enhancements** - Stock check, wishlist API, version history, save element as reusable, element builder move/preview
- **License Version Check** - Platform checks for available version upgrades
- **Preinstalled Utilities** - 5 new bundled components: background-editor, focal-point-editor, gradient-creator, shadow-editor, translation-editor
- **Help Content** - New Italian Okta SSO setup guide; updated Turkish search engines documentation
- **Localization** - Added translation support to 5 previously unlocalized admin areas

### Fixed

- Theme pagination repeating installed themes on every page
- Shipping method wizard using hardcoded USD instead of site default currency
- Blog form save error on post creation
- Various bug fixes across admin and storefront

### Changed

- **Admin UI Modernization** - Replaced all native browser dialogs with styled modal components across the admin interface
- Optimized theme browse page performance (eliminated redundant API calls)
- Improved admin styling consistency across license and site settings pages
- Updated preinstalled utility component packages

---

## [1.1.0] - 2026-03-15

### Added

- **Remote Backup Storage** - Multi-provider backup system with setup wizard
  - Google Drive and Dropbox storage providers for off-site backups
  - Restore from remote backup support
- **Shopify Migration** - Standalone migration tool for importing data from Shopify
- **API Documentation** - Internationalized API docs with multi-language support
- **Theme SDK v2.0** - Extended theme manifest with new fields for niche, style, videos, assets, and responsive tokens
- Hotfix visibility in merchant admin interface

### Fixed

- Shopify order import handling for edge cases
- Translation catalog corrections across 456 language files (~2,600 fixes)
- Help system memory optimization for low-memory installations
- Admin status badge color improvements

### Changed

- Theme manifest engine field is now optional with automatic fallback
- Manifest schema allows additional properties for forward compatibility

---

## [1.0.3] - 2026-03-13

### Added

- **Shopify Migration Wizard** - Full import pipeline with robust rollback
- **Resource-Aware Installation** - Tiered service configuration based on available resources
- 7 additional help documentation languages (Hindi, Indonesian, Italian, Korean, Turkish, Vietnamese, Thai)

### Fixed

- Domain SSL: improved fallback when background workers are unavailable
- Domain SSL: automatic NGINX SSL config on certificate upload
- Maintenance mode now persists across restarts
- Product grid styling in page builder canvas
- Various admin template fixes

### Changed

- Raised minimum RAM requirement to 4GB

---

## [1.0.2] - 2026-03-12

### Added

- **Hotfix Delivery System** - Lightweight critical patches applied at startup, avoiding full image pulls for small fixes
  - Security hotfixes bypass maintenance windows
- **License Maintenance Renewal** - Renewal pipeline with email notifications
- Refresh License button on License Status admin page
- WooCommerce migration importer improvements
- Dashboard banner for translator local service status

### Fixed

- Translator model download bug and simplified local service UI
- Theme CSS serving and role-aware login redirect

### Changed

- Reduced production image size by excluding translation source files

---

## [1.0.1] - 2026-03-12

### Fixed

- **Email Language System** - Emails now sent in the customer's browsing language instead of always English
  - Proper fallback chain: user preference, site default, then English
  - Language captured at checkout time for order-related emails
- License and marketplace checkout emails now respect the customer's locale
- Hero element background not rendering in page builder canvas
- Visitor analytics now excludes bot and admin traffic from reporting
- Improved timeout handling for provider installations

### Added

- Email templates and translations for license checkout and account invitation

---

## [1.0.0] - 2026-03-10

First stable release of the Spwig Self-Hosted eCommerce Platform.

### Platform

- **48 apps** providing full eCommerce functionality
- **Single-tenant architecture** - each merchant gets their own installation
- **Component marketplace** - themes, integrations, and utilities via updates.spwig.com
- **16 admin languages** built-in (Arabic, German, English, Spanish, French, Hindi, Indonesian, Italian, Japanese, Korean, Portuguese, Russian, Thai, Turkish, Vietnamese, Chinese)
- **AI translation service** for customer-facing content

### Core Features

- Product catalog with variants, digital products, bundles, subscriptions, and 3D configurator
- Order management with fulfillment, refunds, and multi-location inventory
- Cart with guest checkout, vouchers, gift cards, and loyalty programs
- Customer accounts with wishlists, bookings, and messaging
- Blog with social connector publishing (Facebook, Instagram, LinkedIn, Twitter)
- Visual page builder with drag-and-drop elements
- Form builder for custom merchant forms

### Integrations

- **Payment providers**: Stripe, PayPal, Square, Revolut, Airwallex, Adyen
- **Shipping providers**: FedEx, UPS, USPS, Australia Post, Canada Post, NinjaVan
- **Email providers**: Gmail API, SMTP (plus built-in SMTP server)
- **Exchange rate providers**: Fixer, XE, CurrencyLayer, ExchangeRatesAPI, Open Exchange Rates
- **SMS providers**: Twilio, Twilio WhatsApp
- **SEO generators**: DataForSEO, Semrush, AI SEO
- **Product feeds**: Google Merchant Center

### Admin & Operations

- Role-based access control with custom staff roles
- Affiliate and referral program management
- Webhook system with 30+ event types
- Setup wizard for merchant onboarding
- Headless API for custom frontends
- POS system with terminal provider support

### Infrastructure

- Docker deployment with automated updates
- Redis caching and session management
- PostgreSQL with connection pooling
- S3-compatible object storage
- Automated backup, restore, and rollback
