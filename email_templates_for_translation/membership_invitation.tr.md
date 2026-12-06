---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
{{ store_name }}'de {{ tier_name }} katmanına katılmaya davet edildiniz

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
          Davetlisiniz
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          {{ store_name }}'de {{ tier_name }} katmanına katılın
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Merhaba {{ first_name|default:'değerli müşterimiz' }},</mj-text>
        <mj-text>
          {{ invited_by }}, sizi {{ store_name }}'de {{ tier_name }} üyesi olmaya davet etti.
          Üyelik avantajlarını kilidini açmak için davetinizi kabul edin.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Daveti Kabul Et" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Bu davet {{ expires_at }} tarihinde sona erer. Beklemiyorsanız bu e-postayı yok sayabilirsiniz.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
{{ store_name }}'de {{ tier_name }} katmanına katılmaya davet edildiniz

Merhaba {{ first_name|default:'değerli müşterimiz' }},

{{ invited_by }}, sizi {{ store_name }}'de {{ tier_name }} üyesi olmaya davet etti. Üyelik avantajlarını kilidini açmak için davetinizi kabul edin.

Davetinizi kabul edin: {{ accept_url }}

Bu davet {{ expires_at }} tarihinde sona erer. Beklemiyorsanız bu e-postayı yok sayabilirsiniz.

Yardıma mı ihtiyacınız var? {{ support_email }} adresine ulaşın