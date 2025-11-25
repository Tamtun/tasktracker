from rest_framework import serializers
from django.utils import timezone
from .models import Employee, Task


# Сериализатор для модели Employee
# Позволяет преобразовывать объекты Employee в JSON и обратно
class EmployeeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(max_length=255, required=True)
    position = serializers.CharField(max_length=255, required=True)

    class Meta:
        model = Employee
        fields = "__all__"

    def validate_full_name(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("ФИО должно содержать минимум 3 символа.")
        return value

    def validate_position(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("Должность должна содержать минимум 2 символа.")
        return value


# Сериализатор для модели Task
# Позволяет преобразовывать объекты Task в JSON и обратно
class TaskSerializer(serializers.ModelSerializer):
    STATUS_CHOICES = ["Назначена", "В работе", "Завершена"]

    title = serializers.CharField(max_length=255, required=True)
    deadline = serializers.DateTimeField(required=True)
    status = serializers.ChoiceField(choices=STATUS_CHOICES, required=True)

    class Meta:
        model = Task
        fields = "__all__"

    def validate_deadline(self, value):
        # Проверяем, что дедлайн не в прошлом
        if value < timezone.now():
            raise serializers.ValidationError("Дедлайн не может быть в прошлом.")
        return value

    def validate(self, attrs):
        parent = attrs.get("parent")
        if parent and self.instance and parent == self.instance:
            raise serializers.ValidationError("Задача не может зависеть сама от себя.")
        return attrs
