---
template_type: membership_request_approved
category: Core E-commerce
---

# Email Template: membership_request_approved

## Subject
تمت الموافقة على عضوية {{ tier_name }} الخاصة بك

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
          مرحباً بك في {{ tier_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">مرحباً {{ first_name }}،</mj-text>
        <mj-text>
          أخبار سارة — تمت الموافقة على طلبك للانضمام إلى {{ tier_name }} في {{ store_name }}.
          مزايا العضوية الخاصة بك نشطة الآن.
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
مرحباً بك في {{ tier_name }}

مرحباً {{ first_name }}،

أخبار سارة — تمت الموافقة على طلبك للانضمام إلى {{ tier_name }} في {{ store_name }}. مزايا العضوية الخاصة بك نشطة الآن.

{{ review_note }}

هل تحتاج إلى مساعدة؟ تواصل مع {{ support_email }}