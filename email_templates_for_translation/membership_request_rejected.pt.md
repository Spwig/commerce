---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
Atualização sobre sua solicitação de adesão {{ tier_name }}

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
        <mj-text font-size="16px">Olá {{ first_name }},</mj-text>
        <mj-text>
          Obrigado pelo seu interesse em {{ tier_name }} na {{ store_name }}. Não nos é possível
          aprovar sua solicitação de adesão neste momento.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Atualização sobre sua solicitação de adesão {{ tier_name }}

Olá {{ first_name }},

Obrigado pelo seu interesse em {{ tier_name }} na {{ store_name }}. Não nos é possível aprovar sua solicitação de adesão neste momento.

{{ review_note }}

Precisa de ajuda? Entre em contato com {{ support_email }}