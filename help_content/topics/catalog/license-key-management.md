---
slug: license-key-management
title_i18n_key: License Key Management
category: products
component: catalog
keywords:
  - license key
  - license template
  - license pool
  - license provider
  - software license
  - activation
  - key generation
  - external license
  - keygen
  - licensespring
  - cryptlex
  - key format
  - bulk keys
  - license sync
url_patterns:
  - /admin/catalog/licensekeytemplate/
  - /admin/catalog/licenseprovider/
  - /admin/catalog/licensepool/
  - /admin/catalog/licensekey/
related:
  - digital-products
  - add-product
published: true
---

License key management lets you control how software license keys are generated, stored, and delivered to customers when they purchase digital products. Spwig supports built-in key generation, pre-loaded key pools, and integrations with external license management services.

## Overview

There are three ways to manage license keys in Spwig:

| Method | Best for |
|--------|---------|
| **License templates** | Automatically generate unique keys in a custom format at the time of purchase |
| **License pools** | Pre-generate a batch of keys in advance for bulk distribution |
| **External providers** | Delegate key generation and management to a third-party service like Keygen.sh |

These methods can be combined — for example, a pool can use a custom template to define the key format, and can optionally sync generated keys to an external provider.

## License key templates

A license key template defines the *format* of generated keys. Templates use a pattern with placeholders that Spwig fills in at generation time.

### Creating a template

1. Navigate to **Catalog > License Key Templates**
2. Click **+ Add License Key Template**
3. Enter a **Name** (e.g., `Standard App License`)
4. Configure the **Pattern** using placeholders (see below)
5. Set the **Prefix** and **Suffix** if needed (e.g., a prefix of `MYAPP` adds `MYAPP-` to every key)
6. Choose the **Separator** character (default: `-`)
7. Set the **Character Set** — the characters used for random segments. The default excludes ambiguous characters like `0` and `O`, `1` and `I`
8. Set **Min/Max Length** for validation
9. Click **Save**

### Pattern placeholders

| Placeholder | Description | Example output |
|-------------|-------------|---------------|
| `{RANDOM:N}` | N random characters from the character set | `{RANDOM:5}` → `K7JXQ` |
| `{CHECKSUM:N}` | N-digit checksum for validation | `{CHECKSUM:2}` → `47` |
| `{PREFIX}` | The template's prefix value | `MYAPP` |
| `{SUFFIX}` | The template's suffix value | `PRO` |
| `{ORDER_ID}` | The order number | `10045` |
| `{PRODUCT_SKU}` | The product's SKU | `SOFTPRO` |
| `{DATE:FORMAT}` | Formatted date | `{DATE:YYMMDD}` → `260318` |

> **Keys must be hard to guess.** A template is only saved or used when its keys have at least 60 bits of randomness, and the admin tells you if it doesn't. Add more `{RANDOM:N}` characters or more characters to the character set (12 random characters from the default set is enough). Each character in the character set must be listed only once, and each is equally likely in a key. Existing templates that are too weak can't be used to issue keys until you fix them.

**Example pattern**: `{PREFIX}-{RANDOM:5}-{RANDOM:5}-{RANDOM:5}-{CHECKSUM:2}`

This produces keys like: `MYAPP-K7JXQ-M3TPR-9BWKN-47`

### Previewing keys

After saving a template, a **Generate Sample Key** action is available on the template list. Use this to verify your pattern produces keys in the expected format before assigning the template to a product.

## License pools

A license pool is a batch of pre-generated keys for a product. Pools are useful when:
- You need keys for physical packaging (retail boxes, printed cards)
- You work with resellers who need batches of keys
- You want keys generated in advance rather than on demand

### Creating a license pool

1. Navigate to **Catalog > License Pools**
2. Click **+ Add License Pool**
3. Fill in the pool details:

| Field | Description |
|-------|-------------|
| **Name** | Descriptive name (e.g., `Retail Pack Q1 2026`) |
| **Product** | The product these keys are for |
| **License Template** | Template for key format (defaults to the product's template) |
| **Total Keys** | How many keys to generate |
| **Key Type** | Perpetual, subscription, or trial |
| **Max Activations** | How many devices each key can activate on |
| **Expires After Days** | Days until the license expires after first activation (leave blank for no expiry) |
| **Pool Expires At** | Date after which unused keys from this pool become invalid |
| **Sync to Provider** | Optionally sync generated keys to an external license provider |

4. Click **Save** — Spwig begins generating the keys in the background

### Pool status

| Status | Meaning |
|--------|---------|
| **Generating** | Keys are being created in the background |
| **Ready** | All keys generated and available for distribution |
| **Depleted** | All keys have been assigned to orders |
| **Expired** | The pool's expiry date has passed |

### Monitoring a pool

The pool list shows how many keys have been distributed vs. total keys generated. Open a pool to see the full list of keys and their individual statuses.

## Device activations and limits

Each key can be active on at most **Max Activations** devices, even when several devices activate at the same moment. A few things to know:

- Activating a device that is already active returns "Device already activated" and doesn't use another slot
- A deactivated device can activate again
- The public licence API only lets people who hold a key deactivate up to twice the key's device limit per key per day, and it allows 30 requests a minute and 500 an hour from one address. Customers can always manage their devices in their account
- The public licence API shows counts only (used, maximum, remaining) and the caller's own activation. It no longer shows other devices' IP addresses or details. You still see everything in the admin
- A key checked with a product ID only validates for its own product. Keys with no product, and keys in a pool that haven't been issued, fail that check

**After upgrading to 1.9.2**, ask your server administrator to run this once, so stored device counts match the real activations:

```
docker exec spwig_shop python manage.py recount_license_activations
```

On a store installed from source, run `docker compose exec web python manage.py recount_license_activations` from the store's folder. It only sets each key's count from its device records. A key found active on more devices than it allows is listed but not changed, and no device is deactivated. The licence key list in the admin flags keys at or over their limit.

### Licence webhooks

Webhook subscriptions for licence events (the **Webhook Subscriptions** list in the admin's Catalog section; it has no sidebar link) now deliver `license.activated`, `license.deactivated`, `device.activated` and `device.deactivated` events, including activations made from a customer's account, which also reach your licence providers. Before 1.9.2 these were not sent.

A subscription's URL must be an `https://` address on the public internet. Saving is refused for an address on a private network or a cloud metadata address, and Spwig checks again before every delivery. A delivery to an unsafe address counts as failed and isn't retried. Deliveries never follow redirects, so a 3xx reply counts as failed. Update older subscriptions that point to an internal address.

## External license providers

External providers are third-party license management services that handle key generation and activation tracking. When a customer completes a purchase, Spwig communicates with the provider to generate and register the key.

### Supported providers

| Provider | Type |
|----------|------|
| **Spwig Built-in License Server** | Built-in — no external account needed |
| **Keygen.sh** | Cloud-based license management API |
| **LicenseSpring** | Enterprise license management |
| **Cryptlex** | License management with offline support |
| **Custom API** | Any REST-based license system |

### Connecting a provider

1. Navigate to **Catalog > License Providers**
2. Click **+ Add License Provider**
3. Fill in the provider details:

| Field | Description |
|-------|-------------|
| **Name** | A label for this connection (e.g., `Keygen Production`) |
| **Provider Type** | Select from the supported providers |
| **API Endpoint** | The provider's API base URL |
| **API Key** | Authentication key for the provider |
| **API Secret** | If required by the provider |

4. Configure sync behaviour:
   - **Sync on Order** — Automatically sync when a customer completes a purchase
   - **Sync on Activation** — Report device activations to the provider
   - **Sync on Deactivation** — Report deactivations (useful for licence transfers and refunds)
   - **Bidirectional Sync** — Allow the provider to update Spwig records via webhooks

5. Click **Save**, then click **Test Connection** to verify the credentials work

### Connection status

Each provider shows one of three connection statuses:

| Status | Meaning |
|--------|---------|
| **Not Tested** | Connection has not been verified yet |
| **Connected** | Last test was successful |
| **Error** | Connection test failed — check the error message |

### Syncing existing licenses

To manually push existing license keys to a provider (for initial setup or after a failed sync), use the **Sync Now** action from the provider list.

## Monitoring sync activity

Navigate to **Catalog > External License Syncs** to review the sync log. Each record shows:
- The license key that was synced
- The provider it was sent to
- Direction (Spwig → Provider or Provider → Spwig)
- Status (Pending, Success, Failed)
- Error details for failed syncs

Failed syncs are retried automatically. You can also force a retry by editing the record and clearing the error.

## Tips

- Use the default character set (`ABCDEFGHJKLMNPQRSTUVWXYZ23456789`) to avoid ambiguous characters that customers often misread — it excludes `0`, `O`, `1`, and `I`.
- Add a `{CHECKSUM}` segment to your template pattern so customers and your support team can quickly detect mistyped keys.
- For high-volume products, use a pool rather than on-demand generation to ensure keys are delivered instantly at checkout.
- Set **Pool Expires At** on seasonal or time-limited key batches so old unused keys are automatically invalidated.
- Always test the provider connection after setup and after any credential changes — a broken connection means customers do not receive their keys.
- If using bidirectional sync, configure your provider's webhook URL to point to your store's license webhook endpoint.
