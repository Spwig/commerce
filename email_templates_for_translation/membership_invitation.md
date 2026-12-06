---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
You're invited to join {{ tier_name }} at {{ store_name }}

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
          You're Invited
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Join {{ tier_name }} at {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Hi {{ first_name|default:'there' }},</mj-text>
        <mj-text>
          {{ invited_by }} has invited you to become a {{ tier_name }} member at {{ store_name }}.
          Accept your invitation to unlock member benefits.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Accept Invitation" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          This invitation expires on {{ expires_at }}. If you weren't expecting it, you can ignore this email.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
You're invited to join {{ tier_name }} at {{ store_name }}

Hi {{ first_name|default:'there' }},

{{ invited_by }} has invited you to become a {{ tier_name }} member at {{ store_name }}. Accept your invitation to unlock member benefits.

Accept your invitation: {{ accept_url }}

This invitation expires on {{ expires_at }}. If you weren't expecting it, you can ignore this email.

Need help? Contact {{ support_email }}
