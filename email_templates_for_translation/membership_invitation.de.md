---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Sie sind eingeladen, {{ tier_name }} bei {{ store_name }} beizutreten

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
          Sie sind eingeladen
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Treten Sie {{ tier_name }} bei {{ store_name }} bei
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Hallo {{ first_name|default:'da' }},</mj-text>
        <mj-text>
          {{ invited_by }} hat Sie eingeladen, Mitglied von {{ tier_name }} bei {{ store_name }} zu werden.
          Nehmen Sie Ihre Einladung an, um die Vorteile für Mitglieder freizuschalten.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Einladung annehmen" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Diese Einladung läuft am {{ expires_at }} ab. Falls Sie diese E-Mail nicht erwartet haben, können Sie sie ignorieren.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Sie sind eingeladen, {{ tier_name }} bei {{ store_name }} beizutreten

Hallo {{ first_name|default:'da' }},

{{ invited_by }} hat Sie eingeladen, Mitglied von {{ tier_name }} bei {{ store_name }} zu werden. Nehmen Sie Ihre Einladung an, um die Vorteile für Mitglieder freizuschalten.

Nehmen Sie Ihre Einladung an: {{ accept_url }}

Diese Einladung läuft am {{ expires_at }} ab. Falls Sie diese E-Mail nicht erwartet haben, können Sie sie ignorieren.

Benötigen Sie Hilfe? Kontaktieren Sie {{ support_email }}