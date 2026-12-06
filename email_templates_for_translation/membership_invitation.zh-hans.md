---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
您受邀加入 {{ store_name }} 的 {{ tier_name }}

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
          您受邀加入
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          加入 {{ store_name }} 的 {{ tier_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">您好 {{ first_name|default:'朋友' }}，</mj-text>
        <mj-text>
          {{ invited_by }} 邀请您成为 {{ store_name }} 的 {{ tier_name }} 会员。
          接受邀请以解锁会员权益。
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="接受邀请" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          此邀请将于 {{ expires_at }} 过期。如果您未预期收到此邮件，请忽略即可。
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
您受邀加入 {{ store_name }} 的 {{ tier_name }}

您好 {{ first_name|default:'朋友' }}，

{{ invited_by }} 邀请您成为 {{ store_name }} 的 {{ tier_name }} 会员。接受邀请以解锁会员权益。

接受您的邀请：{{ accept_url }}

此邀请将于 {{ expires_at }} 过期。如果您未预期收到此邮件，请忽略即可。

需要帮助？请联系 {{ support_email }}