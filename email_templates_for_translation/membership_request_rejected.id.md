---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
Pembaruan permintaan keanggotaan {{ tier_name }} Anda

## HTML Content
<mjml>
  <mj-head>
    <mj-attributes>
      <mj-all font-family="'Helvetica Neue', Helvetica, Arial, sans-serif" />
      <mj-text font-size="14px" color="#333333" line-height="20px" />
      <mj-section background-color="{{ theme.color.background|default:'#ffffff' }}" padding="20px" />
    </mj-attributes>
  </mj-head>
  <mj-body background-color="{{ theme.color.background_secondary|default:'#f9fafb' }}">
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Halo {{ first_name }},</mj-text>
        <mj-text>
          Terima kasih atas ketertarikan Anda pada {{ tier_name }} di {{ store_name }}. Kami tidak dapat
          menyetujui permintaan keanggotaan Anda saat ini.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Pembaruan permintaan keanggotaan {{ tier_name }} Anda

Halo {{ first_name }},

Terima kasih atas ketertarikan Anda pada {{ tier_name }} di {{ store_name }}. Kami tidak dapat menyetujui permintaan keanggotaan Anda saat ini.

{{ review_note }}

Butuh bantuan? Hubungi {{ support_email }}