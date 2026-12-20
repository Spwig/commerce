"""
DRF API Views for Blog.

Provides customer-facing and staff endpoints for:
- Blog posts (CRUD + publish/schedule/draft actions)
- Blog categories (CRUD)
- Blog tags (CRUD)
- Subscriber management (subscribe, verify, unsubscribe, preferences)
- Blog settings (public read)

"""

from django.db.models import Count, F, Prefetch, Q
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django_filters.rest_framework import DjangoFilterBackend
from django_ratelimit.decorators import ratelimit
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)
from rest_framework import filters, status, viewsets
from rest_framework.decorators import (
    action,
    api_view,
    authentication_classes,
    permission_classes,
    throttle_classes,
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from core.api.api_descriptions import (
    STAFF_ACCESS_REQUIRED,
)
from core.api.api_descriptions import (
    VALIDATION_ERROR as API_VALIDATION_ERROR,
)
from core.api.authentication import HeadlessAPIMixin
from core.api.throttling import BROWSING_THROTTLES, BurstRateThrottle, PublicWriteThrottle
from staff_roles.permissions import category_access_permission, staff_has_category

from .models import BlogCategory, BlogPost, BlogSettings, BlogSubscriber, BlogTag
from .serializers import (
    BlogCategoryDetailSerializer,
    BlogCategorySerializer,
    BlogCategoryWriteSerializer,
    BlogPostDetailSerializer,
    BlogPostListSerializer,
    BlogPostWriteSerializer,
    BlogPreferencesSerializer,
    BlogSettingsPublicSerializer,
    BlogSubscribeSerializer,
    BlogTagSerializer,
    BlogTagWriteSerializer,
)
from .subscription_limits import (
    SUBSCRIBE_ANSWER,
    SUBSCRIBE_RATE,
    SUBSCRIBE_RATE_GROUP,
    TOO_MANY_REQUESTS,
    TOO_MANY_REQUESTS_TODAY,
    is_plain_address,
    queue_verification_email,
    wait_before_subscribing,
)

# =============================================================================
# Blog Post ViewSet
# =============================================================================


@extend_schema_view(
    list=extend_schema(
        tags=["Blog"],
        summary=_("List blog posts"),
        description=_(
            "Returns a paginated list of blog posts. "
            "Public access returns published posts only. "
            "Authenticated staff see all statuses. "
            "Supports filtering by category slug, tag slug, featured/pinned flags and status. "
            "Use the `search` param to search across title, excerpt and content. "
            "Supports the `Accept-Language` header for translated title and excerpt."
        ),
        parameters=[
            OpenApiParameter("category__slug", str, description=_("Filter by category slug")),
            OpenApiParameter("tags__slug", str, description=_("Filter by tag slug")),
            OpenApiParameter("is_featured", bool, description=_("Filter featured posts")),
            OpenApiParameter("is_pinned", bool, description=_("Filter pinned posts")),
            OpenApiParameter("status", str, description=_("Filter by status (staff only)")),
            OpenApiParameter("search", str, description=_("Search in title, excerpt, content")),
            OpenApiParameter(
                "ordering",
                str,
                description=_(
                    "Order by: published_at, view_count, reading_time_minutes, created_at (prefix with - for desc)"
                ),
            ),
        ],
    ),
    retrieve=extend_schema(
        tags=["Blog"],
        summary=_("Get blog post"),
        description=_(
            "Returns full blog post detail including content, related posts, and SEO fields. "
            "Increments the view count. "
            "When `content_type` is `page_builder`, `simple_content` is null — "
            "the layout is rendered server-side and not available via API. "
            "Supports the `Accept-Language` header for translated fields."
        ),
    ),
    create=extend_schema(
        tags=["Blog"],
        summary=_("Create blog post"),
        description=_(
            "Create a new blog post. Staff access required. "
            "Slug is auto-generated from title if not provided. "
            "Tags are supplied as a list of tag slugs. "
            "Featured image is supplied as a MediaAsset primary key."
        ),
        responses={
            201: BlogPostDetailSerializer,
            400: OpenApiResponse(description=API_VALIDATION_ERROR),
            403: OpenApiResponse(description=STAFF_ACCESS_REQUIRED),
        },
    ),
    update=extend_schema(
        tags=["Blog"],
        summary=_("Update blog post"),
        description=_("Full update of a blog post. Staff access required."),
    ),
    partial_update=extend_schema(
        tags=["Blog"],
        summary=_("Partially update blog post"),
        description=_("Partial update of a blog post. Staff access required."),
    ),
    destroy=extend_schema(
        tags=["Blog"],
        summary=_("Delete blog post"),
        description=_("Permanently delete a blog post. Staff access required."),
        responses={
            204: OpenApiResponse(description=_("Post deleted")),
            403: OpenApiResponse(description=STAFF_ACCESS_REQUIRED),
        },
    ),
)
class BlogPostViewSet(HeadlessAPIMixin, viewsets.ModelViewSet):
    """
    Blog post API endpoint.

    - list/retrieve: Public (published posts). Staff see all statuses.
    - create/update/destroy: Staff only.
    - publish/schedule/draft: Staff only custom actions.
    """

    lookup_field = "slug"
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["category__slug", "tags__slug", "is_featured", "is_pinned", "status"]
    search_fields = ["title", "excerpt", "simple_content"]
    ordering_fields = ["published_at", "view_count", "reading_time_minutes", "created_at"]
    ordering = ["-is_pinned", "-published_at"]

    def get_queryset(self):
        base = BlogPost.objects.select_related(
            "category", "featured_image", "og_image", "created_by"
        ).prefetch_related("tags")
        if staff_has_category(self.request.user, "content"):
            return base.all()
        return base.filter(status="published", published_at__lte=timezone.now())

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), category_access_permission("content")()]

    def get_throttles(self):
        if self.action in ("list", "retrieve"):
            return [throttle() for throttle in BROWSING_THROTTLES]
        return []

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return BlogPostWriteSerializer
        if self.action == "retrieve":
            return BlogPostDetailSerializer
        return BlogPostListSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        # Increment view count atomically (same as frontend view)
        BlogPost.objects.filter(pk=instance.pk).update(view_count=F("view_count") + 1)
        # Refresh so serializer reports the post-increment value, not the stale in-memory one.
        instance.refresh_from_db(fields=["view_count"])
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    @extend_schema(
        tags=["Blog"],
        summary=_("Publish blog post"),
        description=_(
            "Immediately publish a blog post. Sets status to 'published' and published_at to now if not already set."
        ),
        responses={
            200: BlogPostDetailSerializer,
            400: OpenApiResponse(description=_("Post already published")),
            403: OpenApiResponse(description=STAFF_ACCESS_REQUIRED),
        },
    )
    @action(detail=True, methods=["post"])
    def publish(self, request, slug=None):
        post = self.get_object()
        if post.status == "published":
            return Response(
                {"detail": "Post is already published."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        post.status = "published"
        if not post.published_at:
            post.published_at = timezone.now()
        post.scheduled_at = None
        post.save(update_fields=["status", "published_at", "scheduled_at"])
        return Response(BlogPostDetailSerializer(post, context={"request": request}).data)

    @extend_schema(
        tags=["Blog"],
        summary=_("Schedule blog post"),
        description=_(
            "Schedule a blog post for future publication. Requires `scheduled_at` in the request body (ISO 8601 datetime)."
        ),
        responses={
            200: BlogPostDetailSerializer,
            400: OpenApiResponse(description=_("Missing or past scheduled_at")),
            403: OpenApiResponse(description=STAFF_ACCESS_REQUIRED),
        },
    )
    @action(detail=True, methods=["post"])
    def schedule(self, request, slug=None):
        post = self.get_object()
        scheduled_at = request.data.get("scheduled_at")
        if not scheduled_at:
            return Response(
                {"detail": "scheduled_at is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from rest_framework.fields import DateTimeField

        try:
            scheduled_at = DateTimeField().to_internal_value(scheduled_at)
        except Exception:
            return Response(
                {"detail": "Invalid scheduled_at format. Use ISO 8601 datetime."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if scheduled_at <= timezone.now():
            return Response(
                {"detail": "scheduled_at must be in the future."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        post.status = "scheduled"
        post.scheduled_at = scheduled_at
        post.save(update_fields=["status", "scheduled_at"])
        return Response(BlogPostDetailSerializer(post, context={"request": request}).data)

    @extend_schema(
        tags=["Blog"],
        summary=_("Revert blog post to draft"),
        description=_("Set a blog post status back to draft."),
        responses={
            200: BlogPostDetailSerializer,
            403: OpenApiResponse(description=STAFF_ACCESS_REQUIRED),
        },
    )
    @action(detail=True, methods=["post"])
    def draft(self, request, slug=None):
        post = self.get_object()
        post.status = "draft"
        post.save(update_fields=["status"])
        return Response(BlogPostDetailSerializer(post, context={"request": request}).data)


# =============================================================================
# Blog Category ViewSet
# =============================================================================


@extend_schema_view(
    list=extend_schema(
        tags=["Blog"],
        summary=_("List blog categories"),
        description=_(
            "Returns active blog categories. Staff see all categories including inactive ones. "
            "Supports the `Accept-Language` header for translated name and description."
        ),
    ),
    retrieve=extend_schema(
        tags=["Blog"],
        summary=_("Get blog category"),
        description=_("Returns a single category with SEO fields and child categories."),
    ),
    create=extend_schema(
        tags=["Blog"],
        summary=_("Create blog category"),
        description=_(
            "Create a new blog category. Staff access required. Slug is auto-generated from name if not provided."
        ),
        responses={
            201: BlogCategoryDetailSerializer,
            400: OpenApiResponse(description=API_VALIDATION_ERROR),
            403: OpenApiResponse(description=STAFF_ACCESS_REQUIRED),
        },
    ),
    update=extend_schema(
        tags=["Blog"],
        summary=_("Update blog category"),
        description=_("Full update of a category. Staff access required."),
    ),
    partial_update=extend_schema(
        tags=["Blog"],
        summary=_("Partially update blog category"),
        description=_("Partial update of a category. Staff access required."),
    ),
    destroy=extend_schema(
        tags=["Blog"],
        summary=_("Delete blog category"),
        description=_("Delete a blog category. Staff access required."),
    ),
)
class BlogCategoryViewSet(HeadlessAPIMixin, viewsets.ModelViewSet):
    """
    Blog category API endpoint.

    - list/retrieve: Public (active categories). Staff see all.
    - create/update/destroy: Staff only.
    """

    lookup_field = "slug"
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["sort_order", "name"]
    ordering = ["sort_order", "name"]

    def get_queryset(self):
        base = (
            BlogCategory.objects.select_related("image_asset")
            .prefetch_related(
                Prefetch("children", queryset=BlogCategory.objects.filter(is_active=True))
            )
            .annotate(published_post_count=Count("posts", filter=Q(posts__status="published")))
        )
        if staff_has_category(self.request.user, "content"):
            return base.all()
        return base.filter(is_active=True)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), category_access_permission("content")()]

    def get_throttles(self):
        if self.action in ("list", "retrieve"):
            return [throttle() for throttle in BROWSING_THROTTLES]
        return []

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return BlogCategoryWriteSerializer
        if self.action == "retrieve":
            return BlogCategoryDetailSerializer
        return BlogCategorySerializer


# =============================================================================
# Blog Tag ViewSet
# =============================================================================


@extend_schema_view(
    list=extend_schema(
        tags=["Blog"],
        summary=_("List blog tags"),
        description=_(
            "Returns blog tags that have at least one published post. "
            "Staff see all tags including unused ones. "
            "Supports the `Accept-Language` header for translated tag names."
        ),
    ),
    retrieve=extend_schema(
        tags=["Blog"],
        summary=_("Get blog tag"),
        description=_("Returns a single tag."),
    ),
    create=extend_schema(
        tags=["Blog"],
        summary=_("Create blog tag"),
        description=_(
            "Create a new blog tag. Staff access required. Slug is auto-generated from name if not provided."
        ),
        responses={
            201: BlogTagSerializer,
            400: OpenApiResponse(description=API_VALIDATION_ERROR),
            403: OpenApiResponse(description=STAFF_ACCESS_REQUIRED),
        },
    ),
    update=extend_schema(
        tags=["Blog"],
        summary=_("Update blog tag"),
        description=_("Full update of a tag. Staff access required."),
    ),
    partial_update=extend_schema(
        tags=["Blog"],
        summary=_("Partially update blog tag"),
        description=_("Partial update of a tag. Staff access required."),
    ),
    destroy=extend_schema(
        tags=["Blog"],
        summary=_("Delete blog tag"),
        description=_("Delete a blog tag. Staff access required."),
    ),
)
class BlogTagViewSet(HeadlessAPIMixin, viewsets.ModelViewSet):
    """
    Blog tag API endpoint.

    - list/retrieve: Public. Staff see unused tags too.
    - create/update/destroy: Staff only.
    """

    lookup_field = "slug"
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["name", "post_count"]
    ordering = ["name"]

    def get_queryset(self):
        if staff_has_category(self.request.user, "content"):
            return BlogTag.objects.all()
        return BlogTag.objects.filter(post_count__gt=0)

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAuthenticated(), category_access_permission("content")()]

    def get_throttles(self):
        if self.action in ("list", "retrieve"):
            return [throttle() for throttle in BROWSING_THROTTLES]
        return []

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return BlogTagWriteSerializer
        return BlogTagSerializer


# =============================================================================
# Subscription Function-Based Views
# =============================================================================


@extend_schema(
    tags=["Blog"],
    summary=_("Subscribe to blog notifications"),
    description=_(
        "Subscribe an email address to blog notifications. "
        "Handles new subscriptions, resending verification emails, and resubscribes. "
        "If double opt-in is enabled a verification email will be sent.\n\n"
        "Limits: each visitor IP address may make 5 requests a minute, 20 an hour and 50 a "
        "day, counted together with the storefront subscribe form, signed in or not. Over a "
        "limit the answer is 429 with a Retry-After header. A verification email goes to one "
        "address at most once in 10 minutes and 3 times a day, counting its other spellings "
        "(+tags, dots in Gmail addresses) as the same address; a request in between gets the "
        "same answer, without a new email."
    ),
    request=BlogSubscribeSerializer,
    parameters=[
        OpenApiParameter(
            name="Retry-After",
            type=int,
            location=OpenApiParameter.HEADER,
            response=[429],
            description=_("Seconds to wait before trying again"),
        ),
    ],
    responses={
        200: OpenApiResponse(
            description=_(
                "Handled. The answer is the same whether the address was new, subscribed, "
                "pending or unsubscribed"
            )
        ),
        400: OpenApiResponse(description=_("Validation error or subscriptions disabled")),
        429: OpenApiResponse(
            description=_("Too many requests from this IP address; see Retry-After")
        ),
    },
)
@api_view(["POST"])
@authentication_classes(HeadlessAPIMixin.authentication_classes)
@permission_classes([AllowAny])
@throttle_classes([PublicWriteThrottle])
@ratelimit(key="ip", rate=SUBSCRIBE_RATE, group=SUBSCRIBE_RATE_GROUP, method="POST", block=False)
def blog_subscribe(request):
    """Subscribe an email address to blog notifications.

    Each visitor address (REMOTE_ADDR) may subscribe 5 times a minute, 20 an hour and 50 a day,
    counted with the storefront form. A verification email goes to one address at most once
    in 10 minutes and 3 times a day (see blog.subscription_limits).
    """
    if getattr(request, "limited", False):
        return Response(
            {"success": False, "error": TOO_MANY_REQUESTS},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": "60"},
        )
    wait = wait_before_subscribing(request)
    if wait:
        return Response(
            {"success": False, "error": TOO_MANY_REQUESTS_TODAY},
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            headers={"Retry-After": str(wait)},
        )

    blog_settings = BlogSettings.get_settings()

    if not blog_settings.enable_subscriptions:
        return Response(
            {"success": False, "error": "Subscriptions are currently disabled."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    serializer = BlogSubscribeSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"success": False, "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    email = data["email"]
    name = data.get("name", "")
    frequency = data.get("notification_frequency", blog_settings.default_frequency)
    category_ids = data.get("category_ids", [])
    language_code = data.get("language_code", "en")

    # One answer whatever the address's state, so the API doesn't tell anyone who subscribes
    answer = Response({"success": True, "message": SUBSCRIBE_ANSWER})
    if not is_plain_address(email):
        # A quoted or look-alike spelling of an address: nothing is sent or stored
        return answer

    existing = BlogSubscriber.for_address(email)
    if existing:
        if existing.is_active and existing.verification_status == "verified":
            pass  # Already subscribed
        elif existing.is_active and existing.verification_status == "pending":
            if not existing.verification_email_blocked():
                queue_verification_email(existing, renew=True)
        else:
            # Someone who unsubscribed or bounced asks again. Whatever the double opt-in
            # setting, nothing changes until they confirm the emailed link
            if not existing.verification_email_blocked():
                queue_verification_email(existing, renew=True)
        return answer

    # Create new subscriber
    subscriber = BlogSubscriber.objects.create(
        email=email,
        name=name,
        notification_frequency=frequency,
        language_code=language_code,
        ip_address=request.META.get("REMOTE_ADDR"),
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:500],
    )
    if category_ids:
        subscriber.subscribed_categories.set(category_ids)

    if blog_settings.require_double_opt_in:
        queue_verification_email(subscriber)
    else:
        # A blocked address stays pending, unseen: the visitor gets the usual answer
        if not subscriber.verification_email_blocked():
            subscriber.verify()
    return answer


@extend_schema(
    tags=["Blog"],
    summary=_("Verify blog subscription"),
    description=_(
        "Verify an email subscription using the token sent in the verification email, "
        "with a POST request, for example from a button on the page the link opens. Opening "
        "the link (GET) is refused with 405, so a mail scanner that fetches it verifies no "
        "one. The token is single-use, works for 30 days, and is cleared on successful "
        "verification."
    ),
    responses={
        200: OpenApiResponse(description=_("Subscription verified")),
        404: OpenApiResponse(description=_("Invalid, expired or already-used token")),
        405: OpenApiResponse(description=_("Not a POST request")),
    },
)
@api_view(["POST"])
@authentication_classes(HeadlessAPIMixin.authentication_classes)
@permission_classes([AllowAny])
@throttle_classes([BurstRateThrottle])
def blog_verify_subscription(request, token):
    """Verify an email subscription with the token from its verification email (POST only)."""
    subscriber = BlogSubscriber.awaiting_verification(token)
    if subscriber is None:
        raise Http404("Invalid or expired verification link")
    subscriber.confirm_verification_link(request)
    return Response({"success": True, "message": "Your subscription has been verified. Thank you!"})


@extend_schema(
    tags=["Blog"],
    summary=_("Unsubscribe from blog"),
    description=_(
        "Unsubscribe an email address using the unsubscribe token. "
        "Optionally include a `reason` query parameter. "
        "The unsubscribe token remains stable and can be used for preference management."
    ),
    parameters=[
        OpenApiParameter(
            "reason",
            str,
            location=OpenApiParameter.QUERY,
            description=_("Optional unsubscribe reason"),
            required=False,
        ),
    ],
    responses={
        200: OpenApiResponse(description=_("Successfully unsubscribed")),
        404: OpenApiResponse(description=_("Invalid unsubscribe token")),
    },
)
@api_view(["GET"])
@authentication_classes(HeadlessAPIMixin.authentication_classes)
@permission_classes([AllowAny])
@throttle_classes([BurstRateThrottle])
def blog_unsubscribe(request, token):
    """Unsubscribe from blog notifications via an unsubscribe token."""
    subscriber = get_object_or_404(BlogSubscriber, unsubscribe_token=token)
    if not subscriber.is_active:
        # A link asked for since must not subscribe them again either
        subscriber.cancel_verification_link()
        return Response({"success": True, "message": "You are already unsubscribed."})
    reason = request.query_params.get("reason", "")
    subscriber.unsubscribe(reason=reason)
    return Response({"success": True, "message": "You have been unsubscribed."})


@extend_schema(
    tags=["Blog"],
    summary=_("Get or update subscription preferences"),
    description=_(
        "GET: Returns current subscription preferences for the given unsubscribe token. "
        "PUT: Updates notification frequency, subscribed categories, and language. "
        "The unsubscribe token is used as the authentication mechanism."
    ),
    request=BlogPreferencesSerializer,
    responses={
        200: BlogPreferencesSerializer,
        400: OpenApiResponse(description=API_VALIDATION_ERROR),
        404: OpenApiResponse(description=_("Invalid token or subscription not active")),
    },
)
@api_view(["GET", "PUT"])
@authentication_classes(HeadlessAPIMixin.authentication_classes)
@permission_classes([AllowAny])
@throttle_classes([BurstRateThrottle])
def blog_subscription_preferences(request, token):
    """Get or update blog subscription preferences."""
    subscriber = get_object_or_404(
        BlogSubscriber,
        unsubscribe_token=token,
        is_active=True,
    )

    if request.method == "GET":
        serializer = BlogPreferencesSerializer(
            {
                "notification_frequency": subscriber.notification_frequency,
                "subscribed_categories": subscriber.subscribed_categories.all(),
                "language_code": subscriber.language_code,
                "is_active": subscriber.is_active,
                "verification_status": subscriber.verification_status,
                "email": subscriber.email,
            }
        )
        return Response(serializer.data)

    # PUT
    serializer = BlogPreferencesSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"success": False, "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    update_fields = []

    if "notification_frequency" in data:
        subscriber.notification_frequency = data["notification_frequency"]
        update_fields.append("notification_frequency")

    if "language_code" in data:
        subscriber.language_code = data["language_code"]
        update_fields.append("language_code")

    if update_fields:
        subscriber.save(update_fields=update_fields)

    category_ids = data.get("subscribed_category_ids", [])
    if category_ids:
        subscriber.subscribed_categories.set(category_ids)
    elif "subscribed_category_ids" in request.data:
        # Explicit empty list clears all category preferences (receive all posts)
        subscriber.subscribed_categories.clear()

    return Response(
        {
            "success": True,
            "message": "Preferences updated.",
            "notification_frequency": subscriber.notification_frequency,
            "language_code": subscriber.language_code,
            "subscribed_categories": [
                {"id": c.id, "name": c.name, "slug": c.slug}
                for c in subscriber.subscribed_categories.all()
            ],
        }
    )


# =============================================================================
# Blog Settings View
# =============================================================================


@extend_schema(
    tags=["Blog"],
    summary=_("Get public blog settings"),
    description=_(
        "Returns the public-facing blog configuration including posts per page, "
        "display options (reading time, view count, related posts), "
        "RSS settings, and subscription configuration."
    ),
    responses={200: BlogSettingsPublicSerializer},
)
@api_view(["GET"])
@authentication_classes(HeadlessAPIMixin.authentication_classes)
@permission_classes([AllowAny])
@throttle_classes([BurstRateThrottle])
def blog_settings_api(request):
    """Return the public-facing blog settings."""
    settings = BlogSettings.get_settings()
    serializer = BlogSettingsPublicSerializer(settings)
    return Response(serializer.data)
