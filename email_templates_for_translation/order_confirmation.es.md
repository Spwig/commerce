---
template_type: order_confirmation
category: Core E-commerce
---

# Email Template: order_confirmation

## Subject
Confirmación de pedido #{{ order_number }} - ¡Gracias!

## HTML Content
<mjml>
  <mj-head>
    <mj-attributes>
      <mj-text font-family="Arial, sans-serif" line-height="1.6" />
      <mj-all font-family="Arial, sans-serif" />
    </mj-attributes>
  </mj-head>
  <mj-body background-color="{{ theme.color.background_secondaryondary|default:'#f9fafb' }}">
    <!-- Header -->
    <mj-section background-color="{{ theme.color.background|default:'#ffffff' }}" padding="30px 20px">
      <mj-column>
        <mj-text font-size="28px" font-weight="bold" color="{{ theme.color.text|default:'#1f2937' }}" align="center">
          ¡Gracias por su pedido!
        </mj-text>
        <mj-text font-size="16px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="10px">
          Pedido #{{ order_number }}
        </mj-text>
        <mj-text font-size="14px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center">
          {{ order_date }}
        </mj-text>
      </mj-column>
    </mj-section>

    <!-- Order Timeline -->
    {% include 'email_system/mjml_components/order_timeline.mjml' with stages=timeline_stages %}

    <!-- Order Items -->
    {% include 'email_system/mjml_components/order_items_table.mjml' with items=items %}

    <!-- Payment Summary -->
    <mj-section background-color="{{ theme.color.background|default:'#ffffff' }}" padding="20px">
      <mj-column>
        {% include 'email_system/mjml_components/payment_summary.mjml' with subtotal=subtotal shipping=shipping tax=tax total=total %}
      </mj-column>
    </mj-section>

    {% if estimated_delivery_start %}
    <!-- Delivery Estimate -->
    <mj-section background-color="{{ theme.color.info_light|default:'#dbeafe' }}" padding="20px">
      <mj-column>
        <mj-text font-size="14px" color="{{ theme.color.text|default:'#1f2937' }}" align="center">
          <strong>Estimación de entrega:</strong> {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}
        </mj-text>
      </mj-column>
    </mj-section>
    {% endif %}

    {% if shipping_address %}
    <!-- Shipping Address -->
    <mj-section background-color="{{ theme.color.background|default:'#ffffff' }}" padding="20px">
      <mj-column>
        {% include 'email_system/mjml_components/address_block.mjml' with address=shipping_address title="Shipping Address" %}
      </mj-column>
    </mj-section>
    {% endif %}

    <!-- CTA Button -->
    {% include 'email_system/mjml_components/cta_button.mjml' with url=order_url text="View Order Status" %}

    {% if activation_url %}
    <!-- Guest Account Creation CTA -->
    <mj-section background-color="{{ theme.color.background|default:'#ffffff' }}" padding="20px 20px 10px">
      <mj-column>
        <mj-text font-size="18px" font-weight="bold" color="{{ theme.color.text|default:'#1f2937' }}" align="center">
          Crea tu cuenta
        </mj-text>
        <mj-text font-size="14px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="5px">
          Rastrea tus pedidos, realiza compras más rápido la próxima vez y gestiona tus preferencias.
        </mj-text>
      </mj-column>
    </mj-section>
    {% include 'email_system/mjml_components/cta_button.mjml' with url=activation_url text="Create Your Account" %}
    {% endif %}

    <!-- Support Block -->
    {% include 'email_system/mjml_components/support_block.mjml' %}
  </mj-body>
</mjml>

## Text Content
¡Gracias por su pedido!

Pedido #{{ order_number }}
{{ order_date }}

{% if estimated_delivery_start %}Estimación de entrega: {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}

{% endif %}Artículos del pedido:
{% for item in items %}
- {{ item.name }} (Qty: {{ item.quantity }}) - {{ item.subtotal }}
{% endfor %}

Subtotal: {{ subtotal }}
{% if discount %}Descuento: -{{ discount }}
{% endif %}Envío: {{ shipping }}
Impuesto: {{ tax }}
Total: {{ total }}

{% if shipping_address %}Dirección de envío:
{{ shipping_address.full_address }}

{% endif %}Ver estado del pedido: {{ order_url }}
{% if activation_url %}

Crea tu cuenta
Rastrea tus pedidos, realiza compras más rápido la próxima vez y gestiona tus preferencias.
Crea tu cuenta: {{ activation_url }}
{% endif %}

¿Necesita ayuda?
Correo electrónico: {{ support_email }}
Teléfono: {{ support_phone }}