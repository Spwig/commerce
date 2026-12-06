---
template_type: membership_request_rejected
category: Core E-commerce
---

# Email Template: membership_request_rejected

## Subject
关于您的 {{ tier_name }} 会员申请的最新进展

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
        <mj-text font-size="16px">您好 {{ first_name }}，</mj-text>
        <mj-text>
          感谢您对 {{ store_name }} 的 {{ tier_name }} 会员计划感兴趣。我们目前无法批准您的会员申请。
        </mj-text>
        {% if review_note %}<mj-text font-size="13px" color="{{ theme.color.text_muted|default:'#6b7280' }}">{{ review_note }}</mj-text>{% endif %}
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
关于您的 {{ tier_name }} 会员申请的最新进展

您好 {{ first_name }}，

感谢您对 {{ store_name }} 的 {{ tier_name }} 会员计划感兴趣。我们目前无法批准您的会员申请。

{{ review_note }}

需要帮助？请联系 {{ support_email }}