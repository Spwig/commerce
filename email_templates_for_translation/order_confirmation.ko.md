---
template_type: order_confirmation
category: Core E-commerce
---

# Email Template: order_confirmation

## Subject
주문 확인 #{{ order_number }} - 감사합니다!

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
          주문 감사합니다!
        </mj-text>
        <mj-text font-size="16px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="10px">
          주문 #{{ order_number }}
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
          <strong>예상 배송일:</strong> {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}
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
          계정 생성
        </mj-text>
        <mj-text font-size="14px" color="{{ theme.color.text_muted|default:'#6b7280' }}" align="center" padding-top="5px">
          주문을 추적하고, 다음 번에 더 빠르게 결제하고, 선호도를 관리할 수 있습니다.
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
주문 감사합니다!

주문 #{{ order_number }}
{{ order_date }}

{% if estimated_delivery_start %}예상 배송일: {{ estimated_delivery_start }}{% if estimated_delivery_end != estimated_delivery_start %} - {{ estimated_delivery_end }}{% endif %}

{% endif %}주문 항목:
{% for item in items %}
- {{ item.name }} (수량: {{ item.quantity }}) - {{ item.subtotal }}
{% endfor %}

소계: {{ subtotal }}
{% if discount %}할인: -{{ discount }}
{% endif %}배송비: {{ shipping }}
세금: {{ tax }}
총액: {{ total }}

{% if shipping_address %}배송 주소:
{{ shipping_address.full_address }}

{% endif %}주문 상태 확인: {{ order_url }}
{% if activation_url %}

계정 생성
주문을 추적하고, 다음 번에 더 빠르게 결제하고, 선호도를 관리할 수 있습니다.
계정 생성: {{ activation_url }}
{% endif %}

도움이 필요하신가요?
이메일: {{ support_email }}
전화: {{ support_phone }}