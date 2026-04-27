from django.db.models import Q
from datetime import timedelta

from django.utils import timezone
from rest_framework import mixins, permissions, response, status, viewsets
from rest_framework.decorators import action

from apps.common.permissions import IsAuthenticatedAndActive

from .models import Notification, Report
from .serializers import NotificationSerializer, ReportSerializer
from .services import generate_report


class NotificationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticatedAndActive]
    filterset_fields = ("kind", "level", "is_read")
    ordering_fields = ("created_at",)
    pagination_class = None

    def get_queryset(self):
        return Notification.objects.filter(
            Q(target_user__isnull=True) | Q(target_user=self.request.user)
        ).order_by("-created_at")

    @action(detail=False, methods=["post"], url_path="mark-all-read")
    def mark_all_read(self, request):
        updated = self.get_queryset().filter(is_read=False).update(is_read=True)
        return response.Response({"updated": updated}, status=status.HTTP_200_OK)


class ReportViewSet(viewsets.ModelViewSet):
    queryset = Report.objects.select_related("generated_by").order_by("-created_at")
    serializer_class = ReportSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ("kind", "format", "status")
    ordering_fields = ("created_at", "period_start", "period_end")
    pagination_class = None

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        report = generate_report(
            period_start=serializer.validated_data["period_start"],
            period_end=serializer.validated_data["period_end"],
            generated_by=request.user,
            report_format=serializer.validated_data.get("format", Report.Format.PDF),
            kind=serializer.validated_data.get("kind", Report.Kind.ADHOC),
        )
        output_serializer = self.get_serializer(report)
        return response.Response(output_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="weekly")
    def weekly(self, request):
        period_end = timezone.localdate()
        period_start = period_end - timedelta(days=7)
        reports = [
            generate_report(
                period_start=period_start,
                period_end=period_end,
                generated_by=request.user,
                report_format=report_format,
                kind=Report.Kind.WEEKLY,
            )
            for report_format in (Report.Format.PDF, Report.Format.XLSX)
        ]
        serializer = self.get_serializer(reports, many=True)
        return response.Response(serializer.data, status=status.HTTP_201_CREATED)
