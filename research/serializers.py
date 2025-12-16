# research/serializers.py - PART 1
"""
Research Management Serializers - Enterprise LMS
Complete serializers for research platform
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.db import transaction

from research.models import (
    ResearchArea, ResearchProject, ResearchMilestone,
    Publication, AuthorContribution, Dataset,
    ResearchCollaboration, Institution, Partnership,
    ResearchActivity, ResearchMetrics
)

User = get_user_model()


# ==================== USER SERIALIZER ====================

class UserMinimalSerializer(serializers.ModelSerializer):
    """Minimal user info."""
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'full_name']
        read_only_fields = fields
        ref_name = "ResearchUserMinimal"
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip() or obj.username


# ==================== RESEARCH AREA SERIALIZERS ====================

class ResearchAreaSerializer(serializers.ModelSerializer):
    """Serializer for research areas."""
    project_count = serializers.SerializerMethodField()
    sub_areas = serializers.SerializerMethodField()
    
    class Meta:
        model = ResearchArea
        fields = [
            'id', 'name', 'slug', 'description', 'parent', 'icon',
            'color', 'order', 'is_active', 'project_count', 'sub_areas',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_project_count(self, obj):
        return obj.projects.filter(status__in=['in_progress', 'completed']).count()
    
    def get_sub_areas(self, obj):
        if obj.sub_areas.exists():
            return ResearchAreaMinimalSerializer(obj.sub_areas.all(), many=True).data
        return []


class ResearchAreaMinimalSerializer(serializers.ModelSerializer):
    """Minimal research area info."""
    class Meta:
        model = ResearchArea
        fields = ['id', 'name', 'slug', 'icon', 'color']


# ==================== PROJECT SERIALIZERS ====================

class ResearchMilestoneSerializer(serializers.ModelSerializer):
    """Serializer for project milestones."""
    assigned_to_name = serializers.CharField(source='assigned_to.username', read_only=True)
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = ResearchMilestone
        fields = [
            'id', 'project', 'title', 'description', 'status',
            'due_date', 'completed_date', 'assigned_to', 'assigned_to_name',
            'progress_percentage', 'order', 'is_overdue',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_is_overdue(self, obj):
        if obj.status == 'completed':
            return False
        return timezone.now().date() > obj.due_date


class ResearchProjectListSerializer(serializers.ModelSerializer):
    """Serializer for listing projects."""
    research_area_name = serializers.CharField(source='research_area.name', read_only=True)
    pi_name = serializers.CharField(source='principal_investigator.username', read_only=True)
    team_size = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    
    class Meta:
        model = ResearchProject
        fields = [
            'id', 'title', 'slug', 'abstract', 'research_area',
            'research_area_name', 'status', 'visibility',
            'principal_investigator', 'pi_name', 'team_size',
            'start_date', 'expected_end_date', 'progress',
            'thumbnail', 'view_count', 'citation_count',
            'created_at', 'published_at'
        ]
        read_only_fields = ['view_count', 'citation_count', 'created_at', 'published_at']
    
    def get_team_size(self, obj):
        return obj.co_investigators.count() + 1  # +1 for PI
    
    def get_progress(self, obj):
        milestones = obj.milestones.all()
        if not milestones.exists():
            return 0
        
        completed = milestones.filter(status='completed').count()
        return round((completed / milestones.count()) * 100, 2)


class ResearchProjectDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for a single project."""
    research_area = ResearchAreaSerializer(read_only=True)
    principal_investigator = UserMinimalSerializer(read_only=True)
    co_investigators = UserMinimalSerializer(many=True, read_only=True)
    milestones = ResearchMilestoneSerializer(many=True, read_only=True)
    team_members = serializers.SerializerMethodField()
    progress_summary = serializers.SerializerMethodField()
    metrics = serializers.SerializerMethodField()
    
    class Meta:
        model = ResearchProject
        fields = '__all__'
    
    def get_team_members(self, obj):
        collaborations = obj.collaborations.filter(is_active=True)
        from research.serializers import ResearchCollaborationSerializer
        return ResearchCollaborationSerializer(collaborations, many=True).data
    
    def get_progress_summary(self, obj):
        milestones = obj.milestones.all()
        total = milestones.count()
        
        if total == 0:
            return {
                'total_milestones': 0,
                'completed': 0,
                'in_progress': 0,
                'pending': 0,
                'progress_percentage': 0
            }
        
        completed = milestones.filter(status='completed').count()
        in_progress = milestones.filter(status='in_progress').count()
        pending = milestones.filter(status='pending').count()
        
        return {
            'total_milestones': total,
            'completed': completed,
            'in_progress': in_progress,
            'pending': pending,
            'progress_percentage': round((completed / total) * 100, 2)
        }
    
    def get_metrics(self, obj):
        try:
            metrics = obj.metrics
            return {
                'total_views': metrics.total_views,
                'total_citations': metrics.total_citations,
                'publications_count': metrics.publications_count,
                'datasets_count': metrics.datasets_count,
                'team_size': metrics.team_size
            }
        except ResearchMetrics.DoesNotExist:
            return {
                'total_views': 0,
                'total_citations': 0,
                'publications_count': 0,
                'datasets_count': 0,
                'team_size': obj.co_investigators.count() + 1
            }


class ResearchProjectCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating projects."""
    co_investigator_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = ResearchProject
        fields = [
            'title', 'slug', 'abstract', 'description', 'research_area',
            'keywords', 'status', 'visibility', 'funding_source',
            'grant_number', 'budget', 'start_date', 'expected_end_date',
            'requires_irb', 'irb_approval_number', 'irb_approval_date',
            'thumbnail', 'co_investigator_ids'
        ]
    
    def validate(self, data):
        # Validate dates
        if data.get('expected_end_date') and data.get('start_date'):
            if data['expected_end_date'] < data['start_date']:
                raise serializers.ValidationError(
                    "End date must be after start date"
                )
        
        # Validate IRB
        if data.get('requires_irb'):
            if not data.get('irb_approval_number'):
                raise serializers.ValidationError(
                    "IRB approval number required when IRB is needed"
                )
        
        return data
    
    def create(self, validated_data):
        co_investigator_ids = validated_data.pop('co_investigator_ids', [])
        
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['principal_investigator'] = request.user
        
        project = ResearchProject.objects.create(**validated_data)
        
        # Add co-investigators
        if co_investigator_ids:
            co_investigators = User.objects.filter(id__in=co_investigator_ids)
            project.co_investigators.set(co_investigators)
        
        # Create metrics
        ResearchMetrics.objects.create(
            project=project,
            team_size=project.co_investigators.count() + 1
        )
        
        return project


class ResearchProjectUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating projects."""
    co_investigator_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = ResearchProject
        fields = [
            'title', 'abstract', 'description', 'research_area',
            'keywords', 'status', 'visibility', 'funding_source',
            'grant_number', 'budget', 'expected_end_date',
            'actual_end_date', 'requires_irb', 'irb_approval_number',
            'irb_approval_date', 'thumbnail', 'co_investigator_ids'
        ]
    
    def update(self, instance, validated_data):
        co_investigator_ids = validated_data.pop('co_investigator_ids', None)
        
        # Update published date if status changed to published
        if validated_data.get('status') == 'published' and not instance.published_at:
            validated_data['published_at'] = timezone.now()
        
        project = super().update(instance, validated_data)
        
        # Update co-investigators
        if co_investigator_ids is not None:
            co_investigators = User.objects.filter(id__in=co_investigator_ids)
            project.co_investigators.set(co_investigators)
            
            # Update team size in metrics
            try:
                metrics = project.metrics
                metrics.team_size = project.co_investigators.count() + 1
                metrics.save()
            except ResearchMetrics.DoesNotExist:
                pass
        
        return project


# ==================== MILESTONE SERIALIZERS ====================

class MilestoneCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating milestones."""
    class Meta:
        model = ResearchMilestone
        fields = [
            'project', 'title', 'description', 'status',
            'due_date', 'assigned_to', 'progress_percentage', 'order'
        ]


class MilestoneUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating milestones."""
    class Meta:
        model = ResearchMilestone
        fields = [
            'title', 'description', 'status', 'due_date',
            'completed_date', 'assigned_to', 'progress_percentage'
        ]
    
    def validate(self, data):
        # Auto-set completed_date when status changes to completed
        if data.get('status') == 'completed' and not data.get('completed_date'):
            data['completed_date'] = timezone.now().date()
        
        return data


# ==================== COLLABORATION SERIALIZERS ====================

class ResearchCollaborationSerializer(serializers.ModelSerializer):
    """Serializer for research collaborations."""
    user = UserMinimalSerializer(read_only=True)
    project_title = serializers.CharField(source='project.title', read_only=True)
    
    class Meta:
        model = ResearchCollaboration
        fields = [
            'id', 'project', 'project_title', 'user', 'role',
            'responsibilities', 'can_edit', 'can_manage_team',
            'can_publish', 'joined_at', 'left_at', 'is_active'
        ]
        read_only_fields = ['joined_at']


class AddCollaboratorSerializer(serializers.Serializer):
    """Serializer for adding collaborators."""
    user_id = serializers.UUIDField()
    role = serializers.ChoiceField(choices=ResearchCollaboration.ROLE_CHOICES)
    responsibilities = serializers.CharField(required=False, allow_blank=True)
    can_edit = serializers.BooleanField(default=False)
    can_manage_team = serializers.BooleanField(default=False)
    can_publish = serializers.BooleanField(default=False)


# ==================== INSTITUTION & PARTNERSHIP SERIALIZERS ====================

class InstitutionSerializer(serializers.ModelSerializer):
    """Serializer for institutions."""
    partnership_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Institution
        fields = [
            'id', 'name', 'short_name', 'description', 'website',
            'email', 'phone', 'address', 'city', 'country',
            'logo', 'institution_type', 'is_active',
            'partnership_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_partnership_count(self, obj):
        return obj.partnerships.filter(is_active=True).count()


class PartnershipSerializer(serializers.ModelSerializer):
    """Serializer for partnerships."""
    institution = InstitutionSerializer(read_only=True)
    project_title = serializers.CharField(source='project.title', read_only=True)
    
    class Meta:
        model = Partnership
        fields = [
            'id', 'project', 'project_title', 'institution',
            'partnership_type', 'description', 'start_date',
            'end_date', 'is_active', 'created_at'
        ]
        read_only_fields = ['created_at']


class AddPartnershipSerializer(serializers.Serializer):
    """Serializer for adding partnerships."""
    institution_id = serializers.UUIDField()
    partnership_type = serializers.ChoiceField(choices=Partnership._meta.get_field('partnership_type').choices)
    description = serializers.CharField(required=False, allow_blank=True)
    start_date = serializers.DateField()
    end_date = serializers.DateField(required=False, allow_null=True)


# ==================== ACTIVITY SERIALIZERS ====================

class ResearchActivitySerializer(serializers.ModelSerializer):
    """Serializer for research activities."""
    user = UserMinimalSerializer(read_only=True)
    project_title = serializers.CharField(source='project.title', read_only=True)
    
    class Meta:
        model = ResearchActivity
        fields = [
            'id', 'project', 'project_title', 'user', 'activity_type',
            'description', 'metadata', 'created_at'
        ]
        read_only_fields = fields


# ==================== METRICS SERIALIZERS ====================

class ResearchMetricsSerializer(serializers.ModelSerializer):
    """Serializer for research metrics."""
    project_title = serializers.CharField(source='project.title', read_only=True)
    
    class Meta:
        model = ResearchMetrics
        fields = [
            'id', 'project', 'project_title', 'total_views',
            'total_downloads', 'total_citations', 'publications_count',
            'datasets_count', 'presentations_count', 'team_size',
            'active_collaborators', 'h_index', 'impact_factor',
            'last_calculated'
        ]
        read_only_fields = fields


# research/serializers.py - PART 2
"""
Publications, Datasets, Statistics & Reports Serializers
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone

from research.models import (
    Publication, AuthorContribution, Dataset,
    ResearchProject
)

User = get_user_model()


# ==================== PUBLICATION SERIALIZERS ====================

class AuthorContributionSerializer(serializers.ModelSerializer):
    """Serializer for author contributions."""
    author = serializers.SerializerMethodField()
    
    class Meta:
        model = AuthorContribution
        fields = [
            'id', 'publication', 'author', 'role', 'author_order',
            'affiliation', 'contribution_description'
        ]
    
    def get_author(self, obj):
        from research.serializers import UserMinimalSerializer
        return UserMinimalSerializer(obj.author).data


class PublicationListSerializer(serializers.ModelSerializer):
    """Serializer for listing publications."""
    first_author = serializers.SerializerMethodField()
    project_title = serializers.CharField(source='project.title', read_only=True)
    research_area_name = serializers.CharField(source='research_area.name', read_only=True)
    
    class Meta:
        model = Publication
        fields = [
            'id', 'project', 'project_title', 'title', 'abstract',
            'publication_type', 'status', 'first_author',
            'journal_name', 'conference_name', 'publication_date',
            'doi', 'is_open_access', 'research_area', 'research_area_name',
            'citation_count', 'download_count', 'view_count',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'citation_count', 'download_count', 'view_count',
            'created_at', 'updated_at'
        ]
    
    def get_first_author(self, obj):
        first = obj.authorcontribution_set.filter(
            role='first'
        ).first() or obj.authorcontribution_set.order_by('author_order').first()
        
        if first:
            return {
                'name': first.author.get_full_name(),
                'affiliation': first.affiliation
            }
        return None


class PublicationDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for publications."""
    authors = AuthorContributionSerializer(
        source='authorcontribution_set',
        many=True,
        read_only=True
    )
    project = serializers.SerializerMethodField()
    research_area = serializers.SerializerMethodField()
    pdf_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Publication
        fields = '__all__'
    
    def get_project(self, obj):
        if obj.project:
            from research.serializers import ResearchProjectListSerializer
            return ResearchProjectListSerializer(obj.project).data
        return None
    
    def get_research_area(self, obj):
        if obj.research_area:
            from research.serializers import ResearchAreaMinimalSerializer
            return ResearchAreaMinimalSerializer(obj.research_area).data
        return None
    
    def get_pdf_url(self, obj):
        if obj.pdf_file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.pdf_file.url)
        return None


class PublicationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating publications."""
    author_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Publication
        fields = [
            'project', 'title', 'abstract', 'publication_type', 'status',
            'journal_name', 'conference_name', 'publisher', 'volume',
            'issue', 'pages', 'publication_date', 'doi', 'isbn', 'issn',
            'arxiv_id', 'pmid', 'pdf_file', 'supplementary_materials',
            'external_url', 'preprint_url', 'keywords', 'research_area',
            'is_open_access', 'license_type', 'author_ids'
        ]
    
    def create(self, validated_data):
        author_ids = validated_data.pop('author_ids', [])
        
        publication = Publication.objects.create(**validated_data)
        
        # Add authors
        if author_ids:
            for i, author_id in enumerate(author_ids):
                try:
                    user = User.objects.get(id=author_id)
                    AuthorContribution.objects.create(
                        publication=publication,
                        author=user,
                        author_order=i,
                        role='first' if i == 0 else 'contributor'
                    )
                except User.DoesNotExist:
                    continue
        
        return publication


class PublicationUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating publications."""
    class Meta:
        model = Publication
        fields = [
            'title', 'abstract', 'publication_type', 'status',
            'journal_name', 'conference_name', 'publisher', 'volume',
            'issue', 'pages', 'publication_date', 'doi', 'isbn', 'issn',
            'arxiv_id', 'pmid', 'pdf_file', 'supplementary_materials',
            'external_url', 'preprint_url', 'keywords', 'research_area',
            'is_open_access', 'license_type'
        ]


class AddAuthorSerializer(serializers.Serializer):
    """Serializer for adding authors to publication."""
    user_id = serializers.UUIDField()
    role = serializers.ChoiceField(choices=AuthorContribution.ROLE_CHOICES)
    author_order = serializers.IntegerField(default=0)
    affiliation = serializers.CharField(required=False, allow_blank=True)
    contribution_description = serializers.CharField(required=False, allow_blank=True)


# ==================== DATASET SERIALIZERS ====================

class DatasetListSerializer(serializers.ModelSerializer):
    """Serializer for listing datasets."""
    project_title = serializers.CharField(source='project.title', read_only=True)
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    size_mb = serializers.SerializerMethodField()
    can_access = serializers.SerializerMethodField()
    
    class Meta:
        model = Dataset
        fields = [
            'id', 'project', 'project_title', 'title', 'description',
            'version', 'data_type', 'file_format', 'size_bytes',
            'size_mb', 'access_level', 'license', 'doi',
            'download_count', 'created_by', 'created_by_name',
            'can_access', 'created_at', 'updated_at'
        ]
        read_only_fields = ['download_count', 'created_at', 'updated_at']
    
    def get_size_mb(self, obj):
        if obj.size_bytes:
            return round(obj.size_bytes / (1024 * 1024), 2)
        return 0
    
    def get_can_access(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return obj.access_level == 'public'
        
        user = request.user
        
        # Check access level
        if obj.access_level == 'public':
            return True
        elif obj.access_level == 'registered':
            return True
        elif obj.access_level == 'project_members':
            # Check if user is part of the project
            if obj.project:
                return (
                    obj.project.principal_investigator == user or
                    user in obj.project.co_investigators.all() or
                    obj.project.collaborations.filter(user=user, is_active=True).exists()
                )
        elif obj.access_level == 'restricted':
            return obj.created_by == user or user.is_staff
        
        return False


class DatasetDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for datasets."""
    project = serializers.SerializerMethodField()
    created_by = serializers.SerializerMethodField()
    file_url = serializers.SerializerMethodField()
    codebook_url = serializers.SerializerMethodField()
    can_access = serializers.SerializerMethodField()
    can_download = serializers.SerializerMethodField()
    
    class Meta:
        model = Dataset
        fields = '__all__'
    
    def get_project(self, obj):
        if obj.project:
            from research.serializers import ResearchProjectListSerializer
            return ResearchProjectListSerializer(obj.project).data
        return None
    
    def get_created_by(self, obj):
        if obj.created_by:
            from research.serializers import UserMinimalSerializer
            return UserMinimalSerializer(obj.created_by).data
        return None
    
    def get_file_url(self, obj):
        if obj.dataset_file and self._can_user_access(obj):
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.dataset_file.url)
        return None
    
    def get_codebook_url(self, obj):
        if obj.codebook_file and self._can_user_access(obj):
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.codebook_file.url)
        return None
    
    def get_can_access(self, obj):
        return self._can_user_access(obj)
    
    def get_can_download(self, obj):
        return self._can_user_access(obj) and obj.dataset_file
    
    def _can_user_access(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return obj.access_level == 'public'
        
        user = request.user
        
        if obj.access_level == 'public':
            return True
        elif obj.access_level == 'registered':
            return True
        elif obj.access_level == 'project_members':
            if obj.project:
                return (
                    obj.project.principal_investigator == user or
                    user in obj.project.co_investigators.all() or
                    obj.project.collaborations.filter(user=user, is_active=True).exists()
                )
        elif obj.access_level == 'restricted':
            return obj.created_by == user or user.is_staff
        
        return False


class DatasetCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating datasets."""
    class Meta:
        model = Dataset
        fields = [
            'project', 'title', 'description', 'version', 'data_type',
            'file_format', 'dataset_file', 'codebook_file', 'access_level',
            'license', 'doi', 'citation'
        ]
    
    def create(self, validated_data):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            validated_data['created_by'] = request.user
        
        # Set file size
        if validated_data.get('dataset_file'):
            validated_data['size_bytes'] = validated_data['dataset_file'].size
        
        return super().create(validated_data)


class DatasetUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating datasets."""
    class Meta:
        model = Dataset
        fields = [
            'title', 'description', 'version', 'data_type', 'file_format',
            'access_level', 'license', 'doi', 'citation'
        ]


# ==================== STATISTICS SERIALIZERS ====================

class ProjectStatisticsSerializer(serializers.Serializer):
    """Overall project statistics."""
    total_projects = serializers.IntegerField()
    active_projects = serializers.IntegerField()
    completed_projects = serializers.IntegerField()
    total_publications = serializers.IntegerField()
    total_datasets = serializers.IntegerField()
    total_collaborators = serializers.IntegerField()
    by_status = serializers.DictField()
    by_research_area = serializers.ListField()
    top_projects = serializers.ListField()


class PublicationStatisticsSerializer(serializers.Serializer):
    """Publication statistics."""
    total_publications = serializers.IntegerField()
    published_count = serializers.IntegerField()
    under_review_count = serializers.IntegerField()
    total_citations = serializers.IntegerField()
    by_type = serializers.DictField()
    by_year = serializers.DictField()
    top_cited = serializers.ListField()


class ResearcherStatsSerializer(serializers.Serializer):
    """Individual researcher statistics."""
    total_projects = serializers.IntegerField()
    projects_as_pi = serializers.IntegerField()
    projects_as_co_investigator = serializers.IntegerField()
    total_publications = serializers.IntegerField()
    total_citations = serializers.IntegerField()
    h_index = serializers.IntegerField()
    recent_activity = serializers.ListField()


# ==================== SEARCH & FILTER SERIALIZERS ====================

class AdvancedProjectSearchSerializer(serializers.Serializer):
    """Advanced project search."""
    query = serializers.CharField(required=False, allow_blank=True)
    research_area_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    status = serializers.MultipleChoiceField(
        choices=ResearchProject.STATUS_CHOICES,
        required=False
    )
    visibility = serializers.MultipleChoiceField(
        choices=ResearchProject.VISIBILITY_CHOICES,
        required=False
    )
    start_date_from = serializers.DateField(required=False)
    start_date_to = serializers.DateField(required=False)
    has_funding = serializers.BooleanField(required=False)
    sort_by = serializers.ChoiceField(
        choices=[
            'newest', 'oldest', 'most_viewed', 'most_cited',
            'title_asc', 'title_desc', 'recent_activity'
        ],
        default='newest'
    )
    page = serializers.IntegerField(default=1, min_value=1)
    page_size = serializers.IntegerField(default=20, min_value=1, max_value=100)


class AdvancedPublicationSearchSerializer(serializers.Serializer):
    """Advanced publication search."""
    query = serializers.CharField(required=False, allow_blank=True)
    publication_types = serializers.MultipleChoiceField(
        choices=Publication.TYPE_CHOICES,
        required=False
    )
    status = serializers.MultipleChoiceField(
        choices=Publication.STATUS_CHOICES,
        required=False
    )
    author_id = serializers.UUIDField(required=False)
    year_from = serializers.IntegerField(required=False, min_value=1900)
    year_to = serializers.IntegerField(required=False)
    has_doi = serializers.BooleanField(required=False)
    is_open_access = serializers.BooleanField(required=False)
    sort_by = serializers.ChoiceField(
        choices=[
            'newest', 'oldest', 'most_cited', 'most_downloaded',
            'title_asc', 'title_desc'
        ],
        default='newest'
    )
    page = serializers.IntegerField(default=1, min_value=1)
    page_size = serializers.IntegerField(default=20, min_value=1, max_value=100)


# ==================== EXPORT SERIALIZERS ====================

class ExportProjectsSerializer(serializers.Serializer):
    """Export projects to file."""
    project_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    format = serializers.ChoiceField(
        choices=['csv', 'json', 'bibtex'],
        default='csv'
    )
    include_metrics = serializers.BooleanField(default=False)
    include_publications = serializers.BooleanField(default=False)


class ExportPublicationsSerializer(serializers.Serializer):
    """Export publications to file."""
    publication_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False
    )
    format = serializers.ChoiceField(
        choices=['csv', 'json', 'bibtex', 'ris'],
        default='bibtex'
    )
    include_abstracts = serializers.BooleanField(default=True)


# ==================== BULK OPERATIONS SERIALIZERS ====================

class BulkUpdateProjectsSerializer(serializers.Serializer):
    """Bulk update projects."""
    project_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )
    operation = serializers.ChoiceField(
        choices=['publish', 'archive', 'change_status', 'add_tag']
    )
    status = serializers.ChoiceField(
        choices=ResearchProject.STATUS_CHOICES,
        required=False
    )
    research_area_id = serializers.UUIDField(required=False)


class BulkUpdatePublicationsSerializer(serializers.Serializer):
    """Bulk update publications."""
    publication_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=1
    )
    operation = serializers.ChoiceField(
        choices=['change_status', 'add_to_project', 'set_open_access']
    )
    status = serializers.ChoiceField(
        choices=Publication.STATUS_CHOICES,
        required=False
    )
    project_id = serializers.UUIDField(required=False)
    is_open_access = serializers.BooleanField(required=False)


# ==================== CITATION SERIALIZERS ====================

class CitationSerializer(serializers.Serializer):
    """Generate citations in various formats."""
    publication_id = serializers.UUIDField()
    format = serializers.ChoiceField(
        choices=['apa', 'mla', 'chicago', 'harvard', 'bibtex'],
        default='apa'
    )


class GenerateCitationResponseSerializer(serializers.Serializer):
    """Citation response."""
    citation = serializers.CharField()
    format = serializers.CharField()