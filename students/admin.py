from django.contrib import admin

from .models import Skill, Student, StudentSkill, Education

admin.site.register(Skill)
admin.site.register(Student)
admin.site.register(StudentSkill)
admin.site.register(Education)