from rest_framework import serializers

from .models import Notification, Report


class NotificationSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    lot_code = serializers.CharField(source="lot.code", read_only=True)

    class Meta:
        model = Notification
        fields = (
            "id",
            "kind",
            "level",
            "title",
            "message",
            "product",
            "product_name",
            "lot",
            "lot_code",
            "order",
            "target_user",
            "is_read",
            "emailed_at",
            "metadata",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "kind",
            "level",
            "title",
            "message",
            "product",
            "product_name",
            "lot",
            "lot_code",
            "order",
            "target_user",
            "emailed_at",
            "metadata",
            "created_at",
            "updated_at",
        )


class ReportSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()
    generated_by_name = serializers.CharField(source="generated_by.username", read_only=True)

    class Meta:
        model = Report
        fields = (
            "id",
            "name",
            "kind",
            "format",
            "status",
            "period_start",
            "period_end",
            "file",
            "download_url",
            "generated_by",
            "generated_by_name",
            "metadata",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "name",
            "status",
            "file",
            "download_url",
            "generated_by",
            "generated_by_name",
            "created_at",
            "updated_at",
        )

    def get_download_url(self, obj):
        request = self.context.get("request")
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return obj.file.url if obj.file else ""

    def validate(self, attrs):
        period_start = attrs.get("period_start", getattr(self.instance, "period_start", None))
        period_end = attrs.get("period_end", getattr(self.instance, "period_end", None))
        if period_start and period_end and period_end < period_start:
            raise serializers.ValidationError({"period_end": "The end date must be after or equal to the start date."})
        return attrs
