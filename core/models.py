from django.db import models


# Модель сотрудника
class Employee(models.Model):
    # Полное имя сотрудника
    full_name = models.CharField(max_length=255)
    # Должность сотрудника
    position = models.CharField(max_length=255)

    def __str__(self):
        # Возвращаем имя для удобного отображения в админке и логах
        return self.full_name


# Модель задачи
class Task(models.Model):
    # Название задачи
    title = models.CharField(max_length=255)

    # Родительская задача (связь "задача может зависеть от другой задачи")
    parent = models.ForeignKey(
        "self",  # связь с самой моделью Task
        on_delete=models.SET_NULL,  # при удалении родителя ссылка обнуляется
        null=True,  # поле может быть пустым
        blank=True,  # разрешаем пустое значение в формах
        related_name="children",  # доступ к дочерним задачам через task.children
    )

    # Исполнитель задачи (сотрудник)
    assignee = models.ForeignKey(
        Employee,  # связь с моделью Employee
        on_delete=models.SET_NULL,  # при удалении сотрудника ссылка обнуляется
        null=True,
        blank=True,
        related_name="tasks",  # доступ к задачам сотрудника через employee.tasks
    )

    # Дедлайн задачи
    deadline = models.DateTimeField()

    # Статус задачи (например: "Назначена", "В работе", "Завершена")
    status = models.CharField(max_length=50)

    def __str__(self):
        # Возвращаем название задачи для удобного отображения
        return self.title
