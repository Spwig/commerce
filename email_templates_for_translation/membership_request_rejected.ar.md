---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
تحديث حول طلب عضويتك في {{ tier_name }}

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
        <mj-text font-size="16px">مرحباً {{ first_name }},</mj-text>
        <mj-text>
          شكرًا لاهتمامك بـ {{ tier_name }} في {{ store_name }}. لا يمكننا الموافقة على طلب عضويتك في هذه المرحلة.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
تحديث حول طلب عضويتك في {{ tier_name }}

مرحباً {{ first_name }},

شكرًا لاهتمامك بـ {{ tier_name }} في {{ store_name }}. لا يمكننا الموافقة على طلب عضويتك في هذه المرحلة.

{{ review_note }}

هل تحتاج مساعدة؟ تواصل مع {{ support_email }}