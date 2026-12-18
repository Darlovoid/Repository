from typing import ClassVar, Protocol

from .exceptions import ValidationError
from .models import GradeResult, GradingMode


class GradingStrategy(Protocol):
    """Стратегия оценивания. Все реализации возвращают GradeResult."""

    mode: ClassVar[GradingMode]
    title: ClassVar[str]

    def evaluate(self, grade: int) -> GradeResult: ...


def _validate_grade(grade: int) -> int:
    if isinstance(grade, bool) or not isinstance(grade, int) or not 2 <= grade <= 5:
        raise ValidationError("Оценка должна быть целым числом от 2 до 5")
    return grade


class StandardGrading:
    """Обычное оценивание: 2–5 с текстовой расшифровкой."""

    mode = GradingMode.STANDARD
    title = "Обычное оценивание"
    _LABELS = {
        5: "отлично",
        4: "хорошо",
        3: "удовлетворительно",
        2: "неудовлетворительно",
    }

    def evaluate(self, grade: int) -> GradeResult:
        value = _validate_grade(grade)
        return GradeResult(
            mode=self.mode,
            raw_grade=value,
            text=self._LABELS[value],
            passed=value >= 3,
            score=value * 20,
        )


class RatingGrading:
    """Рейтинговое оценивание: перевод оценки в 100-балльную шкалу."""

    mode = GradingMode.RATING
    title = "Рейтинговое оценивание"

    def evaluate(self, grade: int) -> GradeResult:
        value = _validate_grade(grade)
        score = value * 20
        if score >= 90:
            level = "высокий рейтинг"
        elif score >= 75:
            level = "хороший рейтинг"
        elif score >= 60:
            level = "удовлетворительный рейтинг"
        else:
            level = "низкий рейтинг"
        return GradeResult(
            mode=self.mode,
            raw_grade=value,
            text=f"{score}/100 — {level}",
            passed=score >= 60,
            score=score,
        )


class PassFailGrading:
    """Зачётная система: только «зачтено» / «не зачтено»."""

    mode = GradingMode.PASS_FAIL
    title = "Зачётная система"

    def evaluate(self, grade: int) -> GradeResult:
        value = _validate_grade(grade)
        passed = value >= 3
        return GradeResult(
            mode=self.mode,
            raw_grade=value,
            text="зачтено" if passed else "не зачтено",
            passed=passed,
            score=None,
        )


class GradingStrategyFactory:
    """Дополнительно: фабрика стратегий (Factory + Strategy)."""

    _STRATEGIES: dict[GradingMode, type[GradingStrategy]] = {
        GradingMode.STANDARD: StandardGrading,
        GradingMode.RATING: RatingGrading,
        GradingMode.PASS_FAIL: PassFailGrading,
    }

    @classmethod
    def create(cls, mode: GradingMode | str) -> GradingStrategy:
        try:
            grading_mode = mode if isinstance(mode, GradingMode) else GradingMode(mode)
        except ValueError as error:
            raise ValidationError(f"Неизвестный режим оценивания: {mode}") from error
        return cls._STRATEGIES[grading_mode]()
