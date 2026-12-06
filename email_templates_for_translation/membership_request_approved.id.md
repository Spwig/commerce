---
template_type: membership_request_approved
category: Core E-commerce
---

# Email Template: membership_request_approved

## Subject
Keanggotaan {{ tier_name }} Anda disetujui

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
    <mj-section background-color="{{ theme.color.primary|default:'#2563eb' }}" padding="30px 20px">
      <mj-column>
        <mj-text font-size="26px" font-weight="bold" color="#ffffff" align="center">
          Selamat datang di {{ tier_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Halo {{ first_name }},</mj-text>
        <mj-text>
          Kabar baik — permintaan Anda untuk bergabung dengan {{ tier_name }} di {{ store_name }} telah disetujui.
          Manfaat anggota Anda kini aktif.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Selamat datang di {{ tier_name }}

Halo {{ first_name }},

Kabar baik — permintaan Anda untuk bergabung dengan {{ tier_name }} di {{ store_name }} telah disetujui. Manfaat anggota Anda kini aktif.

{{ review_note }}

Butuh bantuan? Hubungi {{ support_email }}