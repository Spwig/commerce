---
template_type: membership_request_approved
category: Core E-commerce
---

# Email Template: membership_request_approved

## Subject
Ваша подписка {{ tier_name }} одобрена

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
          Добро пожаловать в {{ tier_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Здравствуйте, {{ first_name }},</mj-text>
        <mj-text>
          Хорошие новости — ваша заявка на вступление в {{ tier_name }} в {{ store_name }} одобрена.
          Ваши привилегии участника уже активны.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Добро пожаловать в {{ tier_name }}

Здравствуйте, {{ first_name }},

Хорошие новости — ваша заявка на вступление в {{ tier_name }} в {{ store_name }} одобрена. Ваши привилегии участника уже активны.

{{ review_note }}

Нужна помощь? Свяжитесь с нами: {{ support_email }}