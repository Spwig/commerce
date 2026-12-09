---
template_type: order_confirmation
category: Core E-commerce
---

# Email Template: order_confirmation

## Subject
ยืนยันการสั่งซื้อ #{{ order_number }} - ขอบคุณ!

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
          ขอบคุณสำหรับการสั่งซื้อของคุณ!
        </mj-text>
        <mj-text font-size="16px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="10px">
          หมายเลขการสั่งซื้อ #{{ order_number }}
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
          <strong>ระยะเวลาการจัดส่งที่คาดการณ์:</strong> {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}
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
          สร้างบัญชีของคุณ
        </mj-text>
        <mj-text font-size="14px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="5px">
          ติดตามคำสั่งซื้อของคุณ ชำระเงินเร็วขึ้นในครั้งต่อไป และจัดการตัวเลือกของคุณ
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
ขอบคุณสำหรับการสั่งซื้อของคุณ!

หมายเลขการสั่งซื้อ #{{ order_number }}
{{ order_date }}

{% if estimated_delivery_start %}ระยะเวลาการจัดส่งที่คาดการณ์: {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}

{% endif %}รายการสินค้า:
{% for item in items %}
- {{ item.name }} (จำนวน: {{ item.quantity }}) - {{ item.subtotal }}
{% endfor %}

ยอดรวม: {{ subtotal }}
{% if discount %}ส่วนลด: -{{ discount }}
{% endif %}ค่าจัดส่ง: {{ shipping }}
ภาษี: {{ tax }}
ยอดรวมทั้งหมด: {{ total }}

{% if shipping_address %}ที่อยู่จัดส่ง:
{{ shipping_address.full_address }}

{% endif %}ดูสถานะการสั่งซื้อ: {{ order_url }}
{% if activation_url %}

สร้างบัญชีของคุณ
ติดตามคำสั่งซื้อของคุณ ชำระเงินเร็วขึ้นในครั้งต่อไป และจัดการตัวเลือกของคุณ
สร้างบัญชี: {{ activation_url }}
{% endif %}

ต้องการความช่วยเหลือ?
อีเมล: {{ support_email }}
โทรศัพท์: {{ support_phone }}