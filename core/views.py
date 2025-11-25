from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Count, Q
from .models import Employee, Task
from .serializers import EmployeeSerializer, TaskSerializer


# ViewSet для сотрудников
# Позволяет выполнять CRUD-операции через REST API
class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer

    # Дополнительный эндпоинт: /api/employees/busy/
    # Возвращает список сотрудников, отсортированных по количеству активных задач ("В работе")
    @action(detail=False, methods=["get"])
    def busy(self, request):
        # Аннотируем сотрудников количеством активных задач
        employees = Employee.objects.annotate(
            active_tasks=Count("tasks", filter=Q(tasks__status="В работе"))
        ).order_by(
            "-active_tasks"
        )  # сортировка по убыванию

        # Формируем удобный JSON-ответ
        data = [
            {
                "employee": e.full_name,
                "position": e.position,
                "active_tasks": e.active_tasks,
            }
            for e in employees
        ]
        return Response(data)


# ViewSet для задач
# Позволяет выполнять CRUD-операции через REST API
class TaskViewSet(viewsets.ModelViewSet):
    queryset = Task.objects.all()
    serializer_class = TaskSerializer

    # Дополнительный эндпоинт: /api/tasks/important/
    # Возвращает список "важных" задач (назначенные задачи, от которых зависят задачи в работе)
    @action(detail=False, methods=["get"])
    def important(self, request):
        # Ищем задачи со статусом "Назначена", у которых есть дочерние задачи "В работе"
        important_tasks = Task.objects.filter(
            status="Назначена", children__status="В работе"
        ).distinct()

        # Считаем количество активных задач у сотрудников
        employees = Employee.objects.annotate(
            active_tasks=Count("tasks", filter=Q(tasks__status="В работе"))
        ).order_by(
            "active_tasks"
        )  # сортировка по возрастанию

        # Если сотрудников нет → возвращаем пустой список
        if not employees.exists():
            return Response([])

        # Находим сотрудника с наименьшей нагрузкой
        least_loaded = employees.first()
        result = []

        # Для каждой важной задачи определяем рекомендуемого сотрудника
        for task in important_tasks:
            suggested_employee = least_loaded

            # Если у задачи есть родитель и он назначен на сотрудника
            if task.parent and task.parent.assignee:
                parent_assignee = task.parent.assignee

                # Считаем активные задачи у родителя и у least_loaded
                parent_assignee_active = Task.objects.filter(
                    assignee=parent_assignee, status="В работе"
                ).count()
                least_loaded_active = Task.objects.filter(
                    assignee=least_loaded, status="В работе"
                ).count()

                # Если родитель не перегружен (разница ≤ 2 задач), назначаем его
                if parent_assignee_active <= least_loaded_active + 2:
                    suggested_employee = parent_assignee

            # Добавляем задачу в результат
            result.append(
                {
                    "task": task.title,
                    "deadline": task.deadline,
                    "suggested_employee": suggested_employee.full_name,
                }
            )

        return Response(result)
