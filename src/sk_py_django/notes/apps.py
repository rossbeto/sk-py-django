from django.apps import AppConfig


class NotesConfig(AppConfig):
    name = "sk_py_django.notes"
    label = "notes"

    def ready(self) -> None:
        from .jobs import register_kinds  # noqa: PLC0415 - models must be loaded first

        register_kinds()
