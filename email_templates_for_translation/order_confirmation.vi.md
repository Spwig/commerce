---
template_type: order_confirmation
category: Core E-commerce
---

# Email Template: order_confirmation

## Subject
Xác nhận đơn hàng #{{ order_number }} - Cảm ơn bạn!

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
          Cảm ơn bạn đã đặt hàng!
        </mj-text>
        <mj-text font-size="16px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="10px">
          Đơn hàng #{{ order_number }}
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
          <strong>Thời gian giao hàng dự kiến:</strong> {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}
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
          Tạo tài khoản của bạn
        </mj-text>
        <mj-text font-size="14px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="5px">
          Theo dõi đơn hàng, thanh toán nhanh hơn lần sau và quản lý sở thích của bạn.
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
Cảm ơn bạn đã đặt hàng!

Đơn hàng #{{ order_number }}
{{ order_date }}

{% if estimated_delivery_start %}Thời gian giao hàng dự kiến: {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}

{% endif %}Đơn hàng:
{% for item in items %}
- {{ item.name }} (Số lượng: {{ item.quantity }}) - {{ item.subtotal }}
{% endfor %}

Tổng: {{ subtotal }}
{% if discount %}Giảm giá: -{{ discount }}
{% endif %}Phí vận chuyển: {{ shipping }}
Thuế: {{ tax }}
Tổng cộng: {{ total }}

{% if shipping_address %}Địa chỉ giao hàng:
{{ shipping_address.full_address }}

{% endif %}Xem trạng thái đơn hàng: {{ order_url }}
{% if activation_url %}

Tạo tài khoản của bạn
Theo dõi đơn hàng, thanh toán nhanh hơn lần sau và quản lý sở thích của bạn.
Tạo tài khoản: {{ activation_url }}
{% endif %}

Cần hỗ trợ?
Email: {{ support_email }}
Điện thoại: {{ support_phone }}