from sqladmin import Admin, ModelView
from starlette.applications import Starlette
from app.core.database import engine
from app.models import User, Project, AudioFile, Transcription, Summary, UsageEvent

# Create a separate Starlette app for admin
admin_app = Starlette()
admin = Admin(app=admin_app, engine=engine, title="Speech Transcription Admin")

# Add model views
class UserAdmin(ModelView, model=User):
    column_list = [User.id, User.email, User.name, User.is_member, User.plan, User.created_at]
    column_searchable_list = [User.email, User.name]
    column_filters = [User.is_member, User.plan]

class ProjectAdmin(ModelView, model=Project):
    column_list = [Project.id, Project.name, Project.user_id, Project.created_at]

class AudioFileAdmin(ModelView, model=AudioFile):
    column_list = [AudioFile.id, AudioFile.filename, AudioFile.user_id, AudioFile.duration_sec, AudioFile.original_format, AudioFile.size_bytes, AudioFile.created_at]

class TranscriptionAdmin(ModelView, model=Transcription):
    column_list = [Transcription.id, Transcription.audio_id, Transcription.model, Transcription.language, Transcription.tokens, Transcription.created_at]

class SummaryAdmin(ModelView, model=Summary):
    column_list = [Summary.id, Summary.transcription_id, Summary.model, Summary.created_at]

class UsageEventAdmin(ModelView, model=UsageEvent):
    column_list = [UsageEvent.id, UsageEvent.user_id, UsageEvent.kind, UsageEvent.input_seconds, UsageEvent.output_tokens, UsageEvent.created_at]
    column_filters = [UsageEvent.kind]
    can_create = False
    can_edit = False

admin.add_view(UserAdmin)
admin.add_view(ProjectAdmin)
admin.add_view(AudioFileAdmin)
admin.add_view(TranscriptionAdmin)
admin.add_view(SummaryAdmin)
admin.add_view(UsageEventAdmin)