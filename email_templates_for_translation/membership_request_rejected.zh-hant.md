---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
您的 {{ tier_name }} 會員申請進度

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
        <mj-text font-size="16px">{{ first_name }} 您好，</mj-text>
        <mj-text>
          感謝您對 {{ store_name }} 的 {{ tier_name }} 會員資格感興趣。我們目前無法核准您的會員申請。
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
您的 {{ tier_name }} 會員申請進度

{{ first_name }} 您好，

感謝您對 {{ store_name }} 的 {{ tier_name }} 會員資格感興趣。我們目前無法核准您的會員申請。

{{ review_note }}

需要協助？請聯繫 {{ support_email }}