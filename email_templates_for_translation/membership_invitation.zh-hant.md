---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
您被邀請加入 {{ tier_name }} 的 {{ store_name }}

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
          您被邀請
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          加入 {{ tier_name }} 的 {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Hi {{ first_name|default:'there' }},</mj-text>
        <mj-text>
          {{ invited_by }} 邀請您成為 {{ store_name }} 的 {{ tier_name }} 會員。
          接受您的邀請以解鎖會員優惠。
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Accept Invitation" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          此邀請將於 {{ expires_at }} 到期。如果您未預期此郵件，您可以忽略此郵件。
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
您被邀請加入 {{ tier_name }} 的 {{ store_name }}

Hi {{ first_name|default:'there' }},

{{ invited_by }} 邀請您成為 {{ store_name }} 的 {{ tier_name }} 會員。接受您的邀請以解鎖會員優惠。

接受您的邀請: {{ accept_url }}

此邀請將於 {{ expires_at }} 到期。如果您未預期此郵件，您可以忽略此郵件。

需要幫助？聯繫 {{ support_email }}
