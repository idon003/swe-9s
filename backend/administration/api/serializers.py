from rest_framework import serializers
from vehicles.api.serializers import VehicleSerializer
from vehicles.models import Vehicle
from fueling.models import GasFueling
from maintenance.models import JobAssignment
from fueling.api.serializers import GasFuelingSerializer
from maintenance.api.serializers import JobAssignmentSerializer
from ..models import VehicleReport


class VehicleReportSerializer(serializers.ModelSerializer):
    """Отчёт по ТС за период: заправки и обслуживание считаются на лету."""

    vehicle = VehicleSerializer(read_only=True)
    vehicle_id = serializers.PrimaryKeyRelatedField(
        queryset=Vehicle.objects.all(), write_only=True
    )
    fueling = serializers.SerializerMethodField()
    maintenance = serializers.SerializerMethodField()
    total_fuel = serializers.SerializerMethodField()
    total_maintenance_cost = serializers.SerializerMethodField()

    class Meta:
        model = VehicleReport
        fields = (
            "id",
            "vehicle",
            "vehicle_id",
            "start_date",
            "end_date",
            "fueling",
            "maintenance",
            "total_fuel",
            "total_maintenance_cost",
        )

    def validate(self, attrs):
        if attrs["start_date"] > attrs["end_date"]:
            raise serializers.ValidationError(
                {"end_date": "end_date must not be earlier than start_date"}
            )
        return attrs

    def create(self, validated_data):
        vehicle = validated_data.pop("vehicle_id")
        return VehicleReport.objects.create(vehicle=vehicle, **validated_data)

    def _fuelings(self, obj):
        return GasFueling.objects.filter(
            vehicle=obj.vehicle, date_and_time__range=(obj.start_date, obj.end_date)
        )

    def _jobs(self, obj):
        return JobAssignment.objects.filter(
            vehicle=obj.vehicle, date__range=(obj.start_date, obj.end_date)
        )

    def get_fueling(self, obj):
        return GasFuelingSerializer(
            self._fuelings(obj), many=True, context=self.context
        ).data

    def get_maintenance(self, obj):
        return JobAssignmentSerializer(
            self._jobs(obj), many=True, context=self.context
        ).data

    def get_total_fuel(self, obj):
        return sum(f.amount_of_fuel for f in self._fuelings(obj))

    def get_total_maintenance_cost(self, obj):
        return str(sum((j.maintenance_cost or 0) for j in self._jobs(obj)))
