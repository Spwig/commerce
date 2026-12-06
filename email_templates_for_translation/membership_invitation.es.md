---
template_type: membership_invitation
category: Core E-commerce
---

# Email Template: membership_invitation

## Subject
Estás invitado a unirte a {{ tier_name }} en {{ store_name }}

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
          Estás Invitado
        </mj-text>
        <mj-text font-size="16px" color="#ffffffcc" align="center" padding-top="10px">
          Únete a {{ tier_name }} en {{ store_name }}
        </mj-text>
      </mj-column>
    </mj-section>
    <mj-section>
      <mj-column>
        <mj-text font-size="16px">Hola {{ first_name|default:'amigo' }},</mj-text>
        <mj-text>
          {{ invited_by }} te ha invitado a convertirte en miembro de {{ tier_name }} en {{ store_name }}.
          Acepta tu invitación para desbloquear los beneficios de los miembros.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=accept_url text="Aceptar Invitación" %}
    <mj-section>
      <mj-column>
        <mj-text font-size="12px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          Esta invitación expira el {{ expires_at }}. Si no esperabas este correo, puedes ignorarlo.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
Estás invitado a unirte a {{ tier_name }} en {{ store_name }}

Hola {{ first_name|default:'amigo' }},

{{ invited_by }} te ha invitado a convertirte en miembro de {{ tier_name }} en {{ store_name }}. Acepta tu invitación para desbloquear los beneficios de los miembros.

Acepta tu invitación: {{ accept_url }}

Esta invitación expira el {{ expires_at }}. Si no esperabas este correo, puedes ignorarlo.

¿Necesitas ayuda? Contacta a {{ support_email }}