from Entities.exceptions import ClassificationError


class RulesProvider:
    """
    מנהל את הרישום של strategies לפי סוג דוח.
    מאפשר החלפה קלה בטסטים והרחבה ללא שינוי קוד קיים.
    """

    def __init__(self):
        self._registry: dict = {}

    def register(self, report_type: str, strategy) -> None:
        """רושם strategy לסוג דוח."""
        self._registry[report_type] = strategy

    def get(self, report_type: str):
        """מחזיר את ה-strategy המתאים לסוג הדוח."""
        strategy = self._registry.get(report_type)
        if strategy is None:
            raise ClassificationError(f"No strategy registered for: {report_type}")
        return strategy

    def registered_types(self) -> list:
        """מחזיר את כל סוגי הדוחות הרשומים."""
        return list(self._registry.keys())
