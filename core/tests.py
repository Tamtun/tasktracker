from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.utils import timezone
from datetime import timedelta
from .models import Employee, Task


class EmployeeModelTest(TestCase):
    def test_create_employee(self):
        # Проверяем создание сотрудника и работу метода __str__
        employee = Employee.objects.create(
            full_name="Иван Иванов", position="Разработчик"
        )
        self.assertEqual(str(employee), "Иван Иванов")
        self.assertEqual(employee.position, "Разработчик")


class TaskModelTest(TestCase):
    def test_create_task(self):
        # Проверяем создание задачи и работу метода __str__
        employee = Employee.objects.create(full_name="Петр Петров", position="Менеджер")
        deadline = timezone.now() + timedelta(days=7)
        task = Task.objects.create(
            title="Сделать отчёт",
            assignee=employee,
            status="Назначена",
            deadline=deadline,
        )
        self.assertEqual(str(task), "Сделать отчёт")
        self.assertEqual(task.assignee.full_name, "Петр Петров")
        self.assertEqual(task.status, "Назначена")
        self.assertIsNotNone(task.deadline)


class EmployeeAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.employee = Employee.objects.create(
            full_name="Сергей Сергеев", position="Аналитик"
        )

    def test_get_employees(self):
        # Проверяем получение списка сотрудников через API
        response = self.client.get(reverse("employee-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_create_employee(self):
        # Проверяем создание сотрудника через API
        data = {"full_name": "Мария Смирнова", "position": "HR"}
        response = self.client.post(reverse("employee-list"), data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Employee.objects.count(), 2)


class TaskAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.employee = Employee.objects.create(
            full_name="Алексей Алексеев", position="DevOps"
        )
        self.deadline = timezone.now() + timedelta(days=3)
        self.task = Task.objects.create(
            title="Настроить CI/CD",
            assignee=self.employee,
            status="Назначена",
            deadline=self.deadline,
        )

    def test_get_tasks(self):
        # Проверяем получение списка задач через API
        response = self.client.get(reverse("task-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_update_task_status(self):
        # Проверяем обновление статуса задачи через API
        data = {"status": "В работе"}
        response = self.client.patch(
            reverse("task-detail", args=[self.task.id]), data, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, "В работе")


class BusyEmployeesAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.emp1 = Employee.objects.create(full_name="Иван Иванов", position="Dev")
        self.emp2 = Employee.objects.create(full_name="Петр Петров", position="QA")

        # Создаём задачи для сотрудников
        Task.objects.create(
            title="Задача 1",
            assignee=self.emp1,
            status="В работе",
            deadline=timezone.now() + timedelta(days=3),
        )
        Task.objects.create(
            title="Задача 2",
            assignee=self.emp2,
            status="В работе",
            deadline=timezone.now() + timedelta(days=3),
        )
        Task.objects.create(
            title="Задача 3",
            assignee=self.emp2,
            status="В работе",
            deadline=timezone.now() + timedelta(days=3),
        )

    def test_busy_employees_sorted(self):
        # Проверяем сортировку сотрудников по количеству активных задач
        response = self.client.get(reverse("employee-busy"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["employee"], "Петр Петров")
        self.assertEqual(response.data[0]["active_tasks"], 2)

    def test_busy_employees_empty(self):
        # Проверяем случай, когда сотрудников нет
        Employee.objects.all().delete()
        response = self.client.get(reverse("employee-busy"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])


class ImportantTasksAPITest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.emp1 = Employee.objects.create(
            full_name="Алексей Алексеев", position="DevOps"
        )
        self.emp2 = Employee.objects.create(
            full_name="Мария Смирнова", position="Analyst"
        )

    def test_important_tasks_endpoint(self):
        # Проверяем, что важная задача попадает в выборку
        parent_task = Task.objects.create(
            title="Родительская задача",
            assignee=self.emp1,
            status="В работе",
            deadline=timezone.now() + timedelta(days=5),
        )
        important_task = Task.objects.create(
            title="Важная задача",
            assignee=self.emp2,
            status="Назначена",
            deadline=timezone.now() + timedelta(days=7),
        )
        parent_task.parent = important_task
        parent_task.save()

        response = self.client.get(reverse("task-important"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        tasks = [t["task"] for t in response.data]
        self.assertIn("Важная задача", tasks)

    def test_important_tasks_empty(self):
        # Проверяем случай, когда важных задач нет
        response = self.client.get(reverse("task-important"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_important_tasks_parent_none(self):
        # Проверяем задачу без родителя (не должна попасть в выборку)
        Task.objects.create(
            title="Задача без родителя",
            assignee=self.emp2,
            status="Назначена",
            deadline=timezone.now() + timedelta(days=7),
            parent=None,
        )
        response = self.client.get(reverse("task-important"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])

    def test_important_tasks_parent_not_overloaded(self):
        # Проверяем случай, когда родитель не перегружен → остаётся исполнитель важной задачи
        parent_task = Task.objects.create(
            title="Родительская задача",
            assignee=self.emp1,
            status="В работе",
            deadline=timezone.now() + timedelta(days=5),
        )
        important_task = Task.objects.create(
            title="Важная задача",
            assignee=self.emp2,
            status="Назначена",
            deadline=timezone.now() + timedelta(days=7),
        )
        parent_task.parent = important_task
        parent_task.save()

        response = self.client.get(reverse("task-important"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        suggested = [t["suggested_employee"] for t in response.data]
        self.assertIn("Мария Смирнова", suggested)

    def test_important_tasks_parent_overloaded(self):
        # Проверяем случай, когда родитель перегружен → остаётся исполнитель важной задачи
        parent_task = Task.objects.create(
            title="Родительская задача",
            assignee=self.emp1,
            status="В работе",
            deadline=timezone.now() + timedelta(days=5),
        )
        important_task = Task.objects.create(
            title="Важная задача",
            assignee=self.emp2,
            status="Назначена",
            deadline=timezone.now() + timedelta(days=7),
        )
        parent_task.parent = important_task
        parent_task.save()

        # Перегружаем emp1 дополнительными задачами
        for i in range(5):
            Task.objects.create(
                title=f"Доп. задача {i}",
                assignee=self.emp1,
                status="В работе",
                deadline=timezone.now() + timedelta(days=2),
            )

        response = self.client.get(reverse("task-important"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        suggested = [t["suggested_employee"] for t in response.data]
        self.assertIn("Мария Смирнова", suggested)
