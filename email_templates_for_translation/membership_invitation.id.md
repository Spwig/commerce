---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Anda diundang untuk bergabung dengan {{ tier_name }} di {{ store_name }}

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
        <mj-text font-size="28px" font-weight="bold" color="#ffffff" align="center">
          Anda Diundang
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Bergabunglah dengan {{ tier_name }} di {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Hai {{ first_name|default:'there' }},</mj-text>
        <mj-text>
          {{ invited_by }} telah mengundang Anda untuk menjadi anggota {{ tier_name }} di {{ store_name }}.
          Terima undangan ini untuk mengakses manfaat keanggotaan.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Terima Undangan" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Undangan ini berlaku hingga {{ expires_at }}. Jika Anda tidak menginginkannya, Anda dapat mengabaikan email ini.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Anda diundang untuk bergabung dengan {{ tier_name }} di {{ store_name }}

Hi {{ first_name|default:'there' }},

{{ invited_by }} telah mengundang Anda untuk menjadi anggota {{ tier_name }} di {{ store_name }}. Terima undangan ini untuk mengakses manfaat keanggotaan.

Terima undangan: {{ accept_url }}

Undangan ini berlaku hingga {{ expires_at }}. Jika Anda tidak menginginkannya, Anda dapat mengabaikan email ini.

Butuh bantuan? Hubungi {{ support_email }}

Ingat: Jaga semua sintaks template Django ({{ }}, {% %}), semua tag MJML (<mj-*>), semua atribut HTML, dan semua emoji.