from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import models


class Validated(models.Model):
    """Validate individual ORM writes as well as ModelForms."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def clean(self):
        try:
            self.validate_relationships()
        except ObjectDoesNotExist as error:
            raise ValidationError("A related record does not exist.") from error

    def validate_relationships(self):
        pass


class Owned(Validated):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)

    class Meta:
        abstract = True


class Ordered(Validated):
    position = models.PositiveIntegerField(default=1)

    class Meta:
        abstract = True
        ordering = ["position"]
        constraints = [
            models.CheckConstraint(condition=models.Q(position__gt=0),
                                   name="%(class)s_positive_position")
        ]


class Titled(Ordered):
    title = models.CharField(max_length=180)

    class Meta(Ordered.Meta):
        abstract = True

    def __str__(self):
        return self.title
