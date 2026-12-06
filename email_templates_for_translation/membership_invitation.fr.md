---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Vous êtes invité·e à rejoindre {{ tier_name }} chez {{ store_name }}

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
          Vous êtes invité·e
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Rejoignez {{ tier_name }} chez {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Bonjour {{ first_name|default:'il y a' }},</mj-text>
        <mj-text>
          {{ invited_by }} vous a invité·e à devenir membre {{ tier_name }} chez {{ store_name }}.
          Acceptez votre invitation pour accéder aux avantages réservés aux membres.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Accepter l'invitation" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Cette invitation expirera le {{ expires_at }}. Si vous n'avez pas demandé cela, vous pouvez ignorer cet e-mail.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Vous êtes invité·e à rejoindre {{ tier_name }} chez {{ store_name }}

Bonjour {{ first_name|default:'il y a' }},

{{ invited_by }} vous a invité·e à devenir membre {{ tier_name }} chez {{ store_name }}. Acceptez votre invitation pour accéder aux avantages réservés aux membres.

Acceptez votre invitation : {{ accept_url }}

Cette invitation expirera le {{ expires_at }}. Si vous n'avez pas demandé cela, vous pouvez ignorer cet e-mail.

Besoin d'aide ? Contactez {{ support_email }}

Souvenez-vous : préservez TOUTE la syntaxe Django ({{ }}, {% %}), tous les balises MJML (<mj-*>), tous les attributs HTML et tous les emojis.