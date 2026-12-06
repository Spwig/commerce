---
template_type: membership_request_approved
category: Core E-commerce
---

# Email Template: membership_request_approved

## Subject
您的 {{ tier_name }} 會員資格已獲批准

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
          歡迎加入 {{ tier_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">您好 {{ first_name }}，</mj-text>
        <mj-text>
          好消息——您申請加入 {{ store_name }} 的 {{ tier_name }} 會員資格已獲批准。
          您的會員權益現已生效。
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
歡迎加入 {{ tier_name }}

您好 {{ first_name }}，

好消息——您申請加入 {{ store_name }} 的 {{ tier_name }} 會員資格已獲批准。您的會員權益現已生效。

{{ review_note }}

需要幫助？請聯繫 {{ support_email }}