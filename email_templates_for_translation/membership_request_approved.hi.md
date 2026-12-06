---
template_type: membership_request_approved
category: Core E-commerce
---

# Email Template: membership_request_approved

## Subject
आपका {{ tier_name }} सदस्यता अनुमोदित कर दिया गया है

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
          {{ tier_name }} में स्वागत है
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">हाइ {{ first_name }},</mj-text>
        <mj-text>
          अच्छी खबर — {{ store_name }} पर {{ tier_name }} में शामिल होने के आपका अनुरोध अनुमोदित कर दिया गया है।
          अब आपके सदस्यता लाभ चालू हैं।
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
{{ tier_name }} में स्वागत है

हाइ {{ first_name }},

अच्छी खबर — {{ store_name }} पर {{ tier_name }} में शामिल होने के आपका अनुरोध अनुमोदित कर दिया गया है। अब आपके सदस्यता लाभ चालू हैं।

{{ review_note }}

सहायता की आवश्यकता है? {{ support_email }} पर संपर्क करें