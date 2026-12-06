---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
Обновление по вашему запросу на членство {{ tier_name }}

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
        <mj-text font-size="16px">Здравствуйте, {{ first_name }},</mj-text>
        <mj-text>
          Спасибо за ваш интерес к {{ tier_name }} в {{ store_name }}. В настоящее время мы не можем одобрить ваш запрос на членство.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Обновление по вашему запросу на членство {{ tier_name }}

Здравствуйте, {{ first_name }},

Спасибо за ваш интерес к {{ tier_name }} в {{ store_name }}. В настоящее время мы не можем одобрить ваш запрос на членство.

{{ review_note }}

Нужна помощь? Свяжитесь с нами: {{ support_email }}