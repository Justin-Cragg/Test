from django.contrib import admin
from rules.data.models import Rule, RuleGroup
from rules.data.scheduled_cleanse_models import (
    ScheduledCleanse,
    ScheduledCleanseRuleGroup,
    ScheduledCleanseDisabledRule,
    ScheduledCleanseRun
)


@admin.register(RuleGroup)
class RuleGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'client', 'is_global', 'is_active')
    list_filter = ('client', 'is_global', 'is_active')
    search_fields = ('name',)


@admin.register(Rule)
class RuleAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'group', 'rule_type', 'order', 'is_active')
    list_filter = ('group', 'is_active', 'rule_type', 'client')
    search_fields = ('name', 'description')
    ordering = ('order',)


class ScheduledCleanseRuleGroupInline(admin.TabularInline):
    model = ScheduledCleanseRuleGroup
    extra = 0
    ordering = ('order',)


@admin.register(ScheduledCleanse)
class ScheduledCleanseAdmin(admin.ModelAdmin):
    list_display = ('id', 'client', 'name', 'dataset_type', 'is_enabled', 'created_at')
    list_filter = ('client', 'dataset_type', 'is_enabled')
    search_fields = ('name', 'client__name')
    inlines = [ScheduledCleanseRuleGroupInline]


@admin.register(ScheduledCleanseRuleGroup)
class ScheduledCleanseRuleGroupAdmin(admin.ModelAdmin):
    list_display = ('id', 'scheduled_cleanse', 'rule_group', 'order', 'is_enabled')
    list_filter = ('scheduled_cleanse', 'is_enabled')
    ordering = ('scheduled_cleanse', 'order')


@admin.register(ScheduledCleanseDisabledRule)
class ScheduledCleanseDisabledRuleAdmin(admin.ModelAdmin):
    list_display = ('id', 'rule_group_config', 'rule')
    list_filter = ('rule_group_config',)


@admin.register(ScheduledCleanseRun)
class ScheduledCleanseRunAdmin(admin.ModelAdmin):
    list_display = ('id', 'scheduled_cleanse', 'status', 'trigger_type', 'started_at', 'completed_at')
    list_filter = ('status', 'trigger_type', 'scheduled_cleanse')
    ordering = ('-started_at',)
    readonly_fields = ('started_at', 'completed_at')
