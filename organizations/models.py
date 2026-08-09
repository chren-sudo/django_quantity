from django.db import models


class Department(models.Model):
    legacy_id = models.BigIntegerField("原系统编号", unique=True, null=True, blank=True)
    name = models.CharField("名称", max_length=100)
    parent = models.ForeignKey(
        "self",
        verbose_name="上级机构",
        null=True,
        blank=True,
        related_name="children",
        on_delete=models.PROTECT,
    )
    order = models.PositiveIntegerField("显示顺序", default=0)
    leader = models.CharField("负责人", max_length=50, blank=True)
    phone = models.CharField("联系电话", max_length=20, blank=True)
    email = models.EmailField("邮箱", blank=True)
    is_active = models.BooleanField("启用", default=True)

    class Meta:
        verbose_name = "组织机构"
        verbose_name_plural = verbose_name
        ordering = ["order", "id"]

    def __str__(self):
        return self.name

    def descendant_ids(self, include_self=True):
        result = [self.pk] if include_self else []
        frontier = [self.pk]
        while frontier:
            child_ids = list(
                Department.objects.filter(parent_id__in=frontier).values_list("id", flat=True)
            )
            result.extend(child_ids)
            frontier = child_ids
        return result

    @property
    def full_name(self):
        names = [self.name]
        current = self.parent
        while current:
            names.append(current.name)
            current = current.parent
        return " / ".join(reversed(names))

