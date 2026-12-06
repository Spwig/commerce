---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
आपको {{ store_name }} पर {{ tier_name }} में शामिल होने के लिए आमंत्रित किया गया है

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
          आपका निमंत्रण
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          {{ store_name }} पर {{ tier_name }} में शामिल हों
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">नमस्ते {{ first_name|default:'वहाँ' }},</mj-text>
        <mj-text>
          {{ invited_by }} ने आपको {{ store_name }} पर {{ tier_name }} सदस्य बनने के लिए आमंत्रित किया है।
          सदस्य लाभों को अनलॉक करने के लिए अपना निमंत्रण स्वीकार करें।
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="निमंत्रण स्वीकार करें" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          यह निमंत्रण {{ expires_at }} तक मान्य है। यदि आपने इसकी उम्मीद नहीं की थी, तो आप इस ईमेल को नज़रअंदाज़ कर सकते हैं।
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
आपको {{ store_name }} पर {{ tier_name }} में शामिल होने के लिए आमंत्रित किया गया है

नमस्ते {{ first_name|default:'वहाँ' }},

{{ invited_by }} ने आपको {{ store_name }} पर {{ tier_name }} सदस्य बनने के लिए आमंत्रित किया है। सदस्य लाभों को अनलॉक करने के लिए अपना निमंत्रण स्वीकार करें।

अपना निमंत्रण स्वीकार करें: {{ accept_url }}

यह निमंत्रण {{ expires_at }} तक मान्य है। यदि आपने इसकी उम्मीद नहीं की थी, तो आप इस ईमेल को नज़रअंदाज़ कर सकते हैं।

मदद चाहिए? {{ support_email }} से संपर्क करें