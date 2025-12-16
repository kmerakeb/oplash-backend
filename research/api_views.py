# research/api_views.py - PART 1
"""
Research Management API Views - Enterprise LMS
Projects, Milestones, Collaborations
"""

from rest_framework import viewsets, views, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend

from django.shortcuts import get_object_or_404
from django.db.models import Q, Count, Avg, F
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.db import transaction
from django.core.cache import cache

from research.models import (
    ResearchArea, ResearchProject, ResearchMilestone,
    ResearchCollaboration, ResearchActivity, ResearchMetrics,
    Institution, Partnership
)

from research.serializers import (
    ResearchAreaSerializer, ResearchProjectListSerializer,
    ResearchProjectDetailSerializer, ResearchProjectCreateSerializer,
    ResearchProjectUpdateSerializer, ResearchMilestoneSerializer,
    MilestoneCreateSerializer, MilestoneUpdateSerializer,
    ResearchCollaborationSerializer, AddCollaboratorSerializer,
    InstitutionSerializer, PartnershipSerializer,
    AddPartnershipSerializer, ResearchActivitySerializer,
    ResearchMetricsSerializer
)

import logging

logger = logging.getLogger(__name__)
User = get_user_model()


# ==================== PAGINATION ====================

class StandardPagination(PageNumberPagination):
    """Standard pagination."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== UTILITY FUNCTIONS ====================

def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    """Standard success response."""
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    """Standard error response."""
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


def can_edit_project(project, user):
    """Check if user can edit project."""
    if user.is_staff:
        return True
    
    if project.principal_investigator == user:
        return True
    
    # Check if user is collaborator with edit permission
    collab = project.collaborations.filter(
        user=user,
        is_active=True,
        can_edit=True
    ).exists()
    
    return collab


# ==================== RESEARCH AREAS ====================

class ResearchAreaViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research areas.
    
    Manage research disciplines and classifications.
    """
    serializer_class = ResearchAreaSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering = ['order', 'name']
    
    def get_queryset(self):
        """Get active research areas."""
        return ResearchArea.objects.filter(is_active=True)
    
    def get_permissions(self):
        """Allow anyone to list/retrieve, only admins to modify."""
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAdminUser()]


# ==================== RESEARCH PROJECTS ====================

class ResearchProjectViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research projects.
    
    Complete project lifecycle management.
    """
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['research_area', 'status', 'visibility']
    search_fields = ['title', 'abstract', 'description', 'keywords']
    ordering_fields = ['created_at', 'start_date', 'title', 'view_count', 'citation_count']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get projects based on user role and visibility."""
        user = self.request.user
        
        if user.is_staff:
            # Admins see all projects
            return ResearchProject.objects.select_related(
                'research_area', 'principal_investigator'
            ).prefetch_related('co_investigators')
        
        # Regular users see:
        # - Public projects
        # - Institutional projects (if from same institution)
        # - Projects they're involved in
        queryset = ResearchProject.objects.filter(
            Q(visibility='public') |
            Q(principal_investigator=user) |
            Q(co_investigators=user) |
            Q(collaborations__user=user, collaborations__is_active=True)
        ).distinct()
        
        return queryset.select_related(
            'research_area', 'principal_investigator'
        ).prefetch_related('co_investigators')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return ResearchProjectListSerializer
        elif self.action == 'create':
            return ResearchProjectCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ResearchProjectUpdateSerializer
        return ResearchProjectDetailSerializer
    
    def retrieve(self, request, *args, **kwargs):
        """Get project detail and log view."""
        instance = self.get_object()
        
        # Log view
        instance.view_count = F('view_count') + 1
        instance.save(update_fields=['view_count'])
        instance.refresh_from_db()
        
        # Log activity
        ResearchActivity.objects.create(
            project=instance,
            user=request.user,
            activity_type='project_created',
            description=f"{request.user.username} viewed the project"
        )
        
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """Create new research project."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Project creation failed",
                errors=serializer.errors
            )
        
        project = serializer.save()
        
        # Log activity
        ResearchActivity.objects.create(
            project=project,
            user=request.user,
            activity_type='project_created',
            description=f"Project created by {request.user.username}"
        )
        
        detail_serializer = ResearchProjectDetailSerializer(
            project,
            context={'request': request}
        )
        
        return success_response(
            detail_serializer.data,
            "Project created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    def update(self, request, *args, **kwargs):
        """Update research project."""
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        
        # Check permission
        if not can_edit_project(instance, request.user):
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial
        )
        
        if not serializer.is_valid():
            return error_response(
                "Project update failed",
                errors=serializer.errors
            )
        
        project = serializer.save()
        
        # Log activity
        ResearchActivity.objects.create(
            project=project,
            user=request.user,
            activity_type='status_changed',
            description=f"Project updated by {request.user.username}"
        )
        
        detail_serializer = ResearchProjectDetailSerializer(
            project,
            context={'request': request}
        )
        
        return success_response(
            detail_serializer.data,
            "Project updated successfully"
        )
    
    def destroy(self, request, *args, **kwargs):
        """Delete research project."""
        instance = self.get_object()
        
        # Only PI or admin can delete
        if instance.principal_investigator != request.user and not request.user.is_staff:
            return error_response(
                "Only PI or admin can delete projects",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        instance.delete()
        
        return success_response(
            None,
            "Project deleted successfully",
            status_code=status.HTTP_204_NO_CONTENT
        )
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """
        POST /projects/<id>/publish/
        
        Publish a research project.
        """
        project = self.get_object()
        
        if not can_edit_project(project, request.user):
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        if project.status == 'published':
            return error_response("Project is already published")
        
        project.status = 'published'
        project.visibility = 'public'
        project.published_at = timezone.now()
        project.save()
        
        # Log activity
        ResearchActivity.objects.create(
            project=project,
            user=request.user,
            activity_type='status_changed',
            description="Project published"
        )
        
        serializer = ResearchProjectDetailSerializer(project, context={'request': request})
        
        return success_response(
            serializer.data,
            "Project published successfully"
        )
    
    @action(detail=True, methods=['get'])
    def activities(self, request, pk=None):
        """
        GET /projects/<id>/activities/
        
        Get project activity log.
        """
        project = self.get_object()
        
        activities = project.activities.select_related('user').order_by('-created_at')[:50]
        
        serializer = ResearchActivitySerializer(activities, many=True)
        
        return success_response({
            'activities': serializer.data,
            'total': activities.count()
        })
    
    @action(detail=True, methods=['get'])
    def metrics(self, request, pk=None):
        """
        GET /projects/<id>/metrics/
        
        Get project metrics.
        """
        project = self.get_object()
        
        try:
            metrics = project.metrics
            serializer = ResearchMetricsSerializer(metrics)
            return success_response(serializer.data)
        except ResearchMetrics.DoesNotExist:
            return success_response({
                'message': 'No metrics available',
                'metrics': None
            })
    
    @action(detail=False, methods=['get'])
    def my_projects(self, request):
        """
        GET /projects/my-projects/
        
        Get current user's projects.
        """
        user = request.user
        
        projects = ResearchProject.objects.filter(
            Q(principal_investigator=user) |
            Q(co_investigators=user) |
            Q(collaborations__user=user, collaborations__is_active=True)
        ).distinct()
        
        serializer = ResearchProjectListSerializer(
            projects,
            many=True,
            context={'request': request}
        )
        
        return success_response({
            'projects': serializer.data,
            'total': projects.count()
        })


# ==================== MILESTONES ====================

class ResearchMilestoneViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research milestones.
    
    Manage project milestones and deliverables.
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['project', 'status', 'assigned_to']
    ordering = ['order', 'due_date']
    
    def get_queryset(self):
        """Get milestones user can access."""
        user = self.request.user
        
        if user.is_staff:
            return ResearchMilestone.objects.select_related('project', 'assigned_to')
        
        # Get milestones for projects user is involved in
        return ResearchMilestone.objects.filter(
            Q(project__principal_investigator=user) |
            Q(project__co_investigators=user) |
            Q(project__collaborations__user=user, project__collaborations__is_active=True) |
            Q(assigned_to=user)
        ).distinct().select_related('project', 'assigned_to')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'create':
            return MilestoneCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return MilestoneUpdateSerializer
        return ResearchMilestoneSerializer
    
    def create(self, request, *args, **kwargs):
        """Create milestone."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Milestone creation failed",
                errors=serializer.errors
            )
        
        # Check if user can edit the project
        project_id = serializer.validated_data.get('project')
        try:
            project = ResearchProject.objects.get(id=project_id.id)
        except ResearchProject.DoesNotExist:
            return error_response("Project not found")
        
        if not can_edit_project(project, request.user):
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        milestone = serializer.save()
        
        # Log activity
        ResearchActivity.objects.create(
            project=project,
            user=request.user,
            activity_type='milestone_completed',
            description=f"Milestone '{milestone.title}' created"
        )
        
        response_serializer = ResearchMilestoneSerializer(milestone)
        
        return success_response(
            response_serializer.data,
            "Milestone created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def mark_completed(self, request, pk=None):
        """
        POST /milestones/<id>/mark-completed/
        
        Mark milestone as completed.
        """
        milestone = self.get_object()
        
        if not can_edit_project(milestone.project, request.user):
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        milestone.status = 'completed'
        milestone.completed_date = timezone.now().date()
        milestone.progress_percentage = 100
        milestone.save()
        
        # Log activity
        ResearchActivity.objects.create(
            project=milestone.project,
            user=request.user,
            activity_type='milestone_completed',
            description=f"Milestone '{milestone.title}' completed"
        )
        
        serializer = ResearchMilestoneSerializer(milestone)
        
        return success_response(
            serializer.data,
            "Milestone marked as completed"
        )


# ==================== COLLABORATIONS ====================

class ResearchCollaborationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research collaborations.
    
    Manage team members and roles.
    """
    serializer_class = ResearchCollaborationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['project', 'user', 'role', 'is_active']
    
    def get_queryset(self):
        """Get collaborations user can access."""
        user = self.request.user
        
        if user.is_staff:
            return ResearchCollaboration.objects.select_related('project', 'user')
        
        # Get collaborations for projects user is involved in
        return ResearchCollaboration.objects.filter(
            Q(project__principal_investigator=user) |
            Q(project__co_investigators=user) |
            Q(user=user)
        ).distinct().select_related('project', 'user')
    
    @action(detail=False, methods=['post'])
    def add_collaborator(self, request):
        """
        POST /collaborations/add-collaborator/
        
        Add collaborator to project.
        """
        serializer = AddCollaboratorSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Failed to add collaborator",
                errors=serializer.errors
            )
        
        # Get project from context or request
        project_id = request.data.get('project_id')
        if not project_id:
            return error_response("project_id is required")
        
        try:
            project = ResearchProject.objects.get(id=project_id)
        except ResearchProject.DoesNotExist:
            return error_response("Project not found")
        
        # Check permission - only PI or users with manage_team permission
        if project.principal_investigator != request.user:
            can_manage = project.collaborations.filter(
                user=request.user,
                is_active=True,
                can_manage_team=True
            ).exists()
            
            if not can_manage and not request.user.is_staff:
                return error_response(
                    "Permission denied",
                    status_code=status.HTTP_403_FORBIDDEN
                )
        
        user_id = serializer.validated_data['user_id']
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return error_response("User not found")
        
        # Create collaboration
        collaboration, created = ResearchCollaboration.objects.update_or_create(
            project=project,
            user=user,
            defaults={
                'role': serializer.validated_data['role'],
                'responsibilities': serializer.validated_data.get('responsibilities', ''),
                'can_edit': serializer.validated_data.get('can_edit', False),
                'can_manage_team': serializer.validated_data.get('can_manage_team', False),
                'can_publish': serializer.validated_data.get('can_publish', False),
                'is_active': True
            }
        )
        
        # Log activity
        ResearchActivity.objects.create(
            project=project,
            user=request.user,
            activity_type='team_member_added',
            description=f"{user.username} added as {collaboration.get_role_display()}"
        )
        
        response_serializer = ResearchCollaborationSerializer(collaboration)
        
        message = "Collaborator added" if created else "Collaborator updated"
        
        return success_response(
            response_serializer.data,
            message,
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
    
# research/api_views.py - PART 2
"""
Publications, Datasets & Institutions
"""

from rest_framework import viewsets, views, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny

from django.shortcuts import get_object_or_404
from django.db.models import Q, F
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.http import FileResponse
from rest_framework.parsers import MultiPartParser, FormParser

from research.models import (
    Publication, AuthorContribution, Dataset,
    Institution, Partnership, ResearchProject,
    ResearchActivity
)

from research.serializers import (
    PublicationListSerializer, PublicationDetailSerializer,
    PublicationCreateSerializer, PublicationUpdateSerializer,
    AddAuthorSerializer, DatasetListSerializer,
    DatasetDetailSerializer, DatasetCreateSerializer,
    DatasetUpdateSerializer, InstitutionSerializer,
    PartnershipSerializer, AddPartnershipSerializer
)

import logging
import os

logger = logging.getLogger(__name__)
User = get_user_model()


def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


# ==================== PUBLICATIONS ====================

class PublicationViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research publications.
    
    Manage papers, articles, and academic publications.
    """
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter, DjangoFilterBackend]
    filterset_fields = ['publication_type', 'status', 'research_area', 'is_open_access']
    search_fields = ['title', 'abstract', 'keywords', 'authors__username']
    ordering_fields = ['publication_date', 'created_at', 'citation_count', 'download_count']
    ordering = ['-publication_date']
    
    def get_queryset(self):
        """Get publications based on visibility."""
        user = self.request.user
        
        if user.is_staff:
            return Publication.objects.prefetch_related('authors')
        
        # Regular users see published publications or their own
        return Publication.objects.filter(
            Q(status='published') |
            Q(authors=user) |
            Q(project__principal_investigator=user) |
            Q(project__co_investigators=user)
        ).distinct().prefetch_related('authors')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return PublicationListSerializer
        elif self.action == 'create':
            return PublicationCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PublicationUpdateSerializer
        return PublicationDetailSerializer
    
    def get_permissions(self):
        """Allow anyone to view published publications."""
        if self.action in ['list', 'retrieve'] and self.request.query_params.get('status') == 'published':
            return [AllowAny()]
        return [IsAuthenticated()]
    
    def retrieve(self, request, *args, **kwargs):
        """Get publication detail and log view."""
        instance = self.get_object()
        
        # Log view
        instance.view_count = F('view_count') + 1
        instance.save(update_fields=['view_count'])
        instance.refresh_from_db()
        
        serializer = self.get_serializer(instance)
        return success_response(serializer.data)
    
    def create(self, request, *args, **kwargs):
        """Create publication."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Publication creation failed",
                errors=serializer.errors
            )
        
        publication = serializer.save()
        
        # Log activity if linked to project
        if publication.project:
            ResearchActivity.objects.create(
                project=publication.project,
                user=request.user,
                activity_type='publication_added',
                description=f"Publication '{publication.title}' added"
            )
        
        detail_serializer = PublicationDetailSerializer(
            publication,
            context={'request': request}
        )
        
        return success_response(
            detail_serializer.data,
            "Publication created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        GET /publications/<id>/download/
        
        Download publication PDF.
        """
        publication = self.get_object()
        
        if not publication.pdf_file:
            return error_response("No PDF file available")
        
        # Log download
        publication.download_count = F('download_count') + 1
        publication.save(update_fields=['download_count'])
        
        # Serve file
        file_path = publication.pdf_file.path
        
        if os.path.exists(file_path):
            response = FileResponse(
                open(file_path, 'rb'),
                content_type='application/pdf'
            )
            response['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
            return response
        else:
            return error_response(
                "File not found",
                status_code=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def add_author(self, request, pk=None):
        """
        POST /publications/<id>/add-author/
        
        Add author to publication.
        """
        publication = self.get_object()
        
        # Check permission
        is_author = publication.authors.filter(id=request.user.id).exists()
        if not is_author and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        serializer = AddAuthorSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Failed to add author",
                errors=serializer.errors
            )
        
        user_id = serializer.validated_data['user_id']
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return error_response("User not found")
        
        # Create or update author contribution
        contribution, created = AuthorContribution.objects.update_or_create(
            publication=publication,
            author=user,
            defaults={
                'role': serializer.validated_data['role'],
                'author_order': serializer.validated_data.get('author_order', 0),
                'affiliation': serializer.validated_data.get('affiliation', ''),
                'contribution_description': serializer.validated_data.get('contribution_description', '')
            }
        )
        
        from research.serializers import AuthorContributionSerializer
        response_serializer = AuthorContributionSerializer(contribution)
        
        message = "Author added" if created else "Author updated"
        
        return success_response(
            response_serializer.data,
            message,
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
    
    @action(detail=True, methods=['delete'], url_path='authors/(?P<author_id>[^/.]+)')
    def remove_author(self, request, pk=None, author_id=None):
        """
        DELETE /publications/<id>/authors/<author_id>/
        
        Remove author from publication.
        """
        publication = self.get_object()
        
        # Check permission
        is_author = publication.authors.filter(id=request.user.id).exists()
        if not is_author and not request.user.is_staff:
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        try:
            contribution = AuthorContribution.objects.get(
                publication=publication,
                author_id=author_id
            )
            contribution.delete()
            
            return success_response(
                None,
                "Author removed from publication"
            )
        except AuthorContribution.DoesNotExist:
            return error_response(
                "Author not found in this publication",
                status_code=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['get'])
    def citation(self, request, pk=None):
        """
        GET /publications/<id>/citation/?format=apa
        
        Generate citation in specified format.
        """
        publication = self.get_object()
        citation_format = request.query_params.get('format', 'apa').lower()
        
        # Get authors
        authors = publication.authorcontribution_set.order_by('author_order')
        author_names = [a.author.get_full_name() for a in authors]
        
        if citation_format == 'apa':
            citation = self._generate_apa_citation(publication, author_names)
        elif citation_format == 'mla':
            citation = self._generate_mla_citation(publication, author_names)
        elif citation_format == 'chicago':
            citation = self._generate_chicago_citation(publication, author_names)
        elif citation_format == 'bibtex':
            citation = self._generate_bibtex_citation(publication, author_names)
        else:
            return error_response(f"Unsupported citation format: {citation_format}")
        
        return success_response({
            'citation': citation,
            'format': citation_format
        })
    
    def _generate_apa_citation(self, pub, authors):
        """Generate APA citation."""
        author_str = ", ".join(authors[:3])
        if len(authors) > 3:
            author_str += ", et al."
        
        year = pub.publication_date.year if pub.publication_date else "n.d."
        
        citation = f"{author_str} ({year}). {pub.title}."
        
        if pub.journal_name:
            citation += f" {pub.journal_name}"
            if pub.volume:
                citation += f", {pub.volume}"
            if pub.issue:
                citation += f"({pub.issue})"
            if pub.pages:
                citation += f", {pub.pages}"
        
        if pub.doi:
            citation += f" https://doi.org/{pub.doi}"
        
        return citation
    
    def _generate_mla_citation(self, pub, authors):
        """Generate MLA citation."""
        if authors:
            citation = f"{authors[0]}."
            if len(authors) > 1:
                citation += f" et al."
        else:
            citation = ""
        
        citation += f' "{pub.title}."'
        
        if pub.journal_name:
            citation += f" {pub.journal_name}"
        
        if pub.publication_date:
            citation += f" {pub.publication_date.year}"
        
        if pub.pages:
            citation += f": {pub.pages}."
        
        return citation
    
    def _generate_chicago_citation(self, pub, authors):
        """Generate Chicago citation."""
        author_str = ", ".join(authors)
        
        citation = f'{author_str}. "{pub.title}."'
        
        if pub.journal_name:
            citation += f" {pub.journal_name}"
        
        if pub.volume:
            citation += f" {pub.volume}"
        if pub.issue:
            citation += f", no. {pub.issue}"
        
        if pub.publication_date:
            citation += f" ({pub.publication_date.year})"
        
        if pub.pages:
            citation += f": {pub.pages}"
        
        citation += "."
        
        return citation
    
    def _generate_bibtex_citation(self, pub, authors):
        """Generate BibTeX citation."""
        key = f"{authors[0].split()[-1] if authors else 'Unknown'}{pub.publication_date.year if pub.publication_date else ''}"
        
        entry_type = 'article' if pub.publication_type == 'journal_article' else 'misc'
        
        bibtex = f"@{entry_type}{{{key},\n"
        bibtex += f"  title = {{{pub.title}}},\n"
        bibtex += f"  author = {{{' and '.join(authors)}}},\n"
        
        if pub.publication_date:
            bibtex += f"  year = {{{pub.publication_date.year}}},\n"
        
        if pub.journal_name:
            bibtex += f"  journal = {{{pub.journal_name}}},\n"
        
        if pub.volume:
            bibtex += f"  volume = {{{pub.volume}}},\n"
        
        if pub.pages:
            bibtex += f"  pages = {{{pub.pages}}},\n"
        
        if pub.doi:
            bibtex += f"  doi = {{{pub.doi}}},\n"
        
        bibtex += "}"
        
        return bibtex


# ==================== DATASETS ====================

class DatasetViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research datasets.
    
    Manage research data files and documentation.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter, DjangoFilterBackend]
    filterset_fields = ['project', 'access_level', 'data_type']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'download_count', 'title']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Get datasets user can access."""
        user = self.request.user
        
        if user.is_staff:
            return Dataset.objects.select_related('project', 'created_by')
        
        # Filter by access level
        queryset = Dataset.objects.filter(
            Q(access_level='public') |
            Q(access_level='registered') |
            Q(created_by=user) |
            Q(project__principal_investigator=user) |
            Q(project__co_investigators=user) |
            Q(project__collaborations__user=user, project__collaborations__is_active=True)
        ).distinct()
        
        return queryset.select_related('project', 'created_by')
    
    def get_serializer_class(self):
        """Return appropriate serializer."""
        if self.action == 'list':
            return DatasetListSerializer
        elif self.action == 'create':
            return DatasetCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return DatasetUpdateSerializer
        return DatasetDetailSerializer
    
    def create(self, request, *args, **kwargs):
        """Create dataset."""
        serializer = self.get_serializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Dataset creation failed",
                errors=serializer.errors
            )
        
        dataset = serializer.save()
        
        # Log activity if linked to project
        if dataset.project:
            ResearchActivity.objects.create(
                project=dataset.project,
                user=request.user,
                activity_type='dataset_uploaded',
                description=f"Dataset '{dataset.title}' uploaded"
            )
        
        detail_serializer = DatasetDetailSerializer(
            dataset,
            context={'request': request}
        )
        
        return success_response(
            detail_serializer.data,
            "Dataset created successfully",
            status_code=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """
        GET /datasets/<id>/download/
        
        Download dataset file.
        """
        dataset = self.get_object()
        
        # Check access
        serializer = DatasetDetailSerializer(dataset, context={'request': request})
        if not serializer.data.get('can_download'):
            return error_response(
                "Access denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        if not dataset.dataset_file:
            return error_response("No file available")
        
        # Log download
        dataset.download_count = F('download_count') + 1
        dataset.save(update_fields=['download_count'])
        
        # Serve file
        file_path = dataset.dataset_file.path
        
        if os.path.exists(file_path):
            response = FileResponse(
                open(file_path, 'rb'),
                content_type='application/octet-stream'
            )
            response['Content-Disposition'] = f'attachment; filename="{os.path.basename(file_path)}"'
            return response
        else:
            return error_response(
                "File not found",
                status_code=status.HTTP_404_NOT_FOUND
            )


# ==================== INSTITUTIONS ====================

class InstitutionViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research institutions.
    
    Manage partner institutions and organizations.
    """
    queryset = Institution.objects.filter(is_active=True)
    serializer_class = InstitutionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'short_name', 'description']
    ordering = ['name']
    
    def get_permissions(self):
        """Allow anyone to view, only admins to modify."""
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return [IsAdminUser()]


# ==================== PARTNERSHIPS ====================

class PartnershipViewSet(viewsets.ModelViewSet):
    """
    ViewSet for research partnerships.
    
    Manage project-institution partnerships.
    """
    serializer_class = PartnershipSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['project', 'institution', 'partnership_type', 'is_active']
    
    def get_queryset(self):
        """Get partnerships user can access."""
        user = self.request.user
        
        if user.is_staff:
            return Partnership.objects.select_related('project', 'institution')
        
        # Get partnerships for projects user is involved in
        return Partnership.objects.filter(
            Q(project__principal_investigator=user) |
            Q(project__co_investigators=user) |
            Q(project__collaborations__user=user, project__collaborations__is_active=True)
        ).distinct().select_related('project', 'institution')
    
    @action(detail=False, methods=['post'])
    def add_partnership(self, request):
        """
        POST /partnerships/add-partnership/
        
        Add partnership to project.
        """
        serializer = AddPartnershipSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Failed to add partnership",
                errors=serializer.errors
            )
        
        project_id = request.data.get('project_id')
        if not project_id:
            return error_response("project_id is required")
        
        try:
            project = ResearchProject.objects.get(id=project_id)
        except ResearchProject.DoesNotExist:
            return error_response("Project not found")
        
        # Check permission
        from research.api_views import can_edit_project
        if not can_edit_project(project, request.user):
            return error_response(
                "Permission denied",
                status_code=status.HTTP_403_FORBIDDEN
            )
        
        institution_id = serializer.validated_data['institution_id']
        
        try:
            institution = Institution.objects.get(id=institution_id)
        except Institution.DoesNotExist:
            return error_response("Institution not found")
        
        # Create partnership
        partnership, created = Partnership.objects.update_or_create(
            project=project,
            institution=institution,
            defaults={
                'partnership_type': serializer.validated_data['partnership_type'],
                'description': serializer.validated_data.get('description', ''),
                'start_date': serializer.validated_data['start_date'],
                'end_date': serializer.validated_data.get('end_date'),
                'is_active': True
            }
        )
        
        response_serializer = PartnershipSerializer(partnership)
        
        message = "Partnership created" if created else "Partnership updated"
        
        return success_response(
            response_serializer.data,
            message,
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
    
# research/api_views.py - PART 3
"""
Statistics, Search, Export & Admin Operations
"""

from rest_framework import views, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny

from django.shortcuts import get_object_or_404
from django.db.models import Q, Count, Avg, Sum
from django.utils import timezone
from django.core.cache import cache
from django.http import HttpResponse

from research.models import (
    ResearchProject, Publication, Dataset,
    ResearchCollaboration, ResearchMetrics
)

from research.serializers import (
    ProjectStatisticsSerializer, PublicationStatisticsSerializer,
    ResearcherStatsSerializer, AdvancedProjectSearchSerializer,
    AdvancedPublicationSearchSerializer, ExportProjectsSerializer,
    ExportPublicationsSerializer, BulkUpdateProjectsSerializer,
    BulkUpdatePublicationsSerializer, ResearchProjectListSerializer,
    PublicationListSerializer
)

import logging
import csv
import io
import json
from datetime import timedelta

logger = logging.getLogger(__name__)


def success_response(data=None, message="Success", status_code=status.HTTP_200_OK):
    response_data = {'success': True, 'message': message}
    if data is not None:
        response_data['data'] = data
    return Response(response_data, status=status_code)


def error_response(message="Error", errors=None, status_code=status.HTTP_400_BAD_REQUEST):
    response_data = {'success': False, 'message': message}
    if errors:
        response_data['errors'] = errors
    return Response(response_data, status=status_code)


# ==================== STATISTICS ====================

class ProjectStatisticsAPIView(views.APIView):
    """
    Overall project statistics.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        """
        GET /api/v1/research/project-statistics/
        
        Get comprehensive project statistics.
        """
        # Check cache
        cache_key = 'research_project_statistics'
        cached = cache.get(cache_key)
        
        if cached and not request.query_params.get('refresh'):
            return success_response(cached)
        
        # Calculate statistics
        total_projects = ResearchProject.objects.count()
        active_projects = ResearchProject.objects.filter(
            status__in=['in_progress', 'data_collection', 'analysis', 'writing']
        ).count()
        completed_projects = ResearchProject.objects.filter(status='completed').count()
        
        total_publications = Publication.objects.count()
        total_datasets = Dataset.objects.count()
        
        # Count unique collaborators
        total_collaborators = ResearchCollaboration.objects.filter(
            is_active=True
        ).values('user').distinct().count()
        
        # By status
        by_status = dict(ResearchProject.objects.values('status').annotate(
            count=Count('id')
        ).values_list('status', 'count'))
        
        # By research area
        by_research_area = list(ResearchProject.objects.filter(
            research_area__isnull=False
        ).values(
            'research_area__name'
        ).annotate(
            count=Count('id')
        ).order_by('-count')[:10].values(
            'research_area__name', 'count'
        ))
        
        # Top projects by citations
        top_projects = ResearchProject.objects.order_by('-citation_count')[:10]
        top_list = [{
            'id': str(p.id),
            'title': p.title,
            'citations': p.citation_count,
            'views': p.view_count,
            'status': p.status
        } for p in top_projects]
        
        stats = {
            'total_projects': total_projects,
            'active_projects': active_projects,
            'completed_projects': completed_projects,
            'total_publications': total_publications,
            'total_datasets': total_datasets,
            'total_collaborators': total_collaborators,
            'by_status': by_status,
            'by_research_area': by_research_area,
            'top_projects': top_list
        }
        
        serializer = ProjectStatisticsSerializer(stats)
        
        # Cache for 30 minutes
        cache.set(cache_key, serializer.data, 1800)
        
        return success_response(serializer.data)


class PublicationStatisticsAPIView(views.APIView):
    """
    Publication statistics.
    """
    permission_classes = [IsAdminUser]
    
    def get(self, request):
        """
        GET /api/v1/research/publication-statistics/
        
        Get publication statistics.
        """
        # Calculate statistics
        total_publications = Publication.objects.count()
        published_count = Publication.objects.filter(status='published').count()
        under_review_count = Publication.objects.filter(status='under_review').count()
        
        total_citations = Publication.objects.aggregate(
            total=Sum('citation_count')
        )['total'] or 0
        
        # By type
        by_type = dict(Publication.objects.values('publication_type').annotate(
            count=Count('id')
        ).values_list('publication_type', 'count'))
        
        # By year
        by_year = dict(Publication.objects.filter(
            publication_date__isnull=False
        ).extra(
            select={'year': 'EXTRACT(year FROM publication_date)'}
        ).values('year').annotate(
            count=Count('id')
        ).values_list('year', 'count'))
        
        # Top cited
        top_cited = Publication.objects.order_by('-citation_count')[:10]
        top_list = [{
            'id': str(p.id),
            'title': p.title,
            'citations': p.citation_count,
            'type': p.publication_type,
            'year': p.publication_date.year if p.publication_date else None
        } for p in top_cited]
        
        stats = {
            'total_publications': total_publications,
            'published_count': published_count,
            'under_review_count': under_review_count,
            'total_citations': total_citations,
            'by_type': by_type,
            'by_year': by_year,
            'top_cited': top_list
        }
        
        serializer = PublicationStatisticsSerializer(stats)
        
        return success_response(serializer.data)


class ResearcherStatsAPIView(views.APIView):
    """
    Individual researcher statistics.
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """
        GET /api/v1/research/my-stats/
        
        Get statistics for current user.
        """
        user = request.user
        
        # Projects
        total_projects = ResearchProject.objects.filter(
            Q(principal_investigator=user) |
            Q(co_investigators=user) |
            Q(collaborations__user=user, collaborations__is_active=True)
        ).distinct().count()
        
        projects_as_pi = ResearchProject.objects.filter(
            principal_investigator=user
        ).count()
        
        projects_as_co_investigator = ResearchProject.objects.filter(
            co_investigators=user
        ).count()
        
        # Publications
        total_publications = Publication.objects.filter(
            authors=user
        ).count()
        
        total_citations = Publication.objects.filter(
            authors=user
        ).aggregate(
            total=Sum('citation_count')
        )['total'] or 0
        
        # Calculate h-index (simplified)
        publications = Publication.objects.filter(
            authors=user
        ).order_by('-citation_count').values_list('citation_count', flat=True)
        
        h_index = 0
        for i, citations in enumerate(publications, 1):
            if citations >= i:
                h_index = i
            else:
                break
        
        # Recent activity
        recent_projects = ResearchProject.objects.filter(
            Q(principal_investigator=user) |
            Q(co_investigators=user)
        ).distinct().order_by('-updated_at')[:5]
        
        recent_activity = [{
            'type': 'project',
            'id': str(p.id),
            'title': p.title,
            'updated_at': p.updated_at
        } for p in recent_projects]
        
        stats = {
            'total_projects': total_projects,
            'projects_as_pi': projects_as_pi,
            'projects_as_co_investigator': projects_as_co_investigator,
            'total_publications': total_publications,
            'total_citations': total_citations,
            'h_index': h_index,
            'recent_activity': recent_activity
        }
        
        serializer = ResearcherStatsSerializer(stats)
        
        return success_response(serializer.data)


# ==================== ADVANCED SEARCH ====================

class AdvancedProjectSearchAPIView(views.APIView):
    """
    Advanced project search with multiple filters.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        """
        POST /api/v1/research/advanced-project-search/
        
        Advanced search for projects.
        """
        serializer = AdvancedProjectSearchSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid search parameters",
                errors=serializer.errors
            )
        
        # Build query
        projects = ResearchProject.objects.filter(visibility='public')
        
        # Text search
        query = serializer.validated_data.get('query')
        if query:
            projects = projects.filter(
                Q(title__icontains=query) |
                Q(abstract__icontains=query) |
                Q(keywords__icontains=query)
            )
        
        # Research areas
        research_area_ids = serializer.validated_data.get('research_area_ids', [])
        if research_area_ids:
            projects = projects.filter(research_area_id__in=research_area_ids)
        
        # Status
        status_list = serializer.validated_data.get('status', [])
        if status_list:
            projects = projects.filter(status__in=status_list)
        
        # Visibility
        visibility_list = serializer.validated_data.get('visibility', [])
        if visibility_list:
            projects = projects.filter(visibility__in=visibility_list)
        
        # Date range
        start_date_from = serializer.validated_data.get('start_date_from')
        start_date_to = serializer.validated_data.get('start_date_to')
        if start_date_from:
            projects = projects.filter(start_date__gte=start_date_from)
        if start_date_to:
            projects = projects.filter(start_date__lte=start_date_to)
        
        # Has funding
        has_funding = serializer.validated_data.get('has_funding')
        if has_funding is not None:
            if has_funding:
                projects = projects.exclude(funding_source='')
            else:
                projects = projects.filter(funding_source='')
        
        # Sorting
        sort_by = serializer.validated_data['sort_by']
        sort_map = {
            'newest': '-created_at',
            'oldest': 'created_at',
            'most_viewed': '-view_count',
            'most_cited': '-citation_count',
            'title_asc': 'title',
            'title_desc': '-title',
            'recent_activity': '-updated_at'
        }
        projects = projects.order_by(sort_map.get(sort_by, '-created_at'))
        
        # Pagination
        page = serializer.validated_data['page']
        page_size = serializer.validated_data['page_size']
        
        start = (page - 1) * page_size
        end = start + page_size
        
        total_count = projects.count()
        results = projects[start:end]
        
        results_serializer = ResearchProjectListSerializer(
            results,
            many=True,
            context={'request': request}
        )
        
        return success_response({
            'projects': results_serializer.data,
            'total': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        })


class AdvancedPublicationSearchAPIView(views.APIView):
    """
    Advanced publication search.
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        """
        POST /api/v1/research/advanced-publication-search/
        
        Advanced search for publications.
        """
        serializer = AdvancedPublicationSearchSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Invalid search parameters",
                errors=serializer.errors
            )
        
        # Build query
        publications = Publication.objects.filter(status='published')
        
        # Text search
        query = serializer.validated_data.get('query')
        if query:
            publications = publications.filter(
                Q(title__icontains=query) |
                Q(abstract__icontains=query) |
                Q(keywords__icontains=query)
            )
        
        # Publication types
        publication_types = serializer.validated_data.get('publication_types', [])
        if publication_types:
            publications = publications.filter(publication_type__in=publication_types)
        
        # Status
        status_list = serializer.validated_data.get('status', [])
        if status_list:
            publications = publications.filter(status__in=status_list)
        
        # Author
        author_id = serializer.validated_data.get('author_id')
        if author_id:
            publications = publications.filter(authors__id=author_id)
        
        # Year range
        year_from = serializer.validated_data.get('year_from')
        year_to = serializer.validated_data.get('year_to')
        if year_from:
            publications = publications.filter(publication_date__year__gte=year_from)
        if year_to:
            publications = publications.filter(publication_date__year__lte=year_to)
        
        # Has DOI
        has_doi = serializer.validated_data.get('has_doi')
        if has_doi is not None:
            if has_doi:
                publications = publications.exclude(doi='')
            else:
                publications = publications.filter(doi='')
        
        # Open access
        is_open_access = serializer.validated_data.get('is_open_access')
        if is_open_access is not None:
            publications = publications.filter(is_open_access=is_open_access)
        
        # Sorting
        sort_by = serializer.validated_data['sort_by']
        sort_map = {
            'newest': '-publication_date',
            'oldest': 'publication_date',
            'most_cited': '-citation_count',
            'most_downloaded': '-download_count',
            'title_asc': 'title',
            'title_desc': '-title'
        }
        publications = publications.order_by(sort_map.get(sort_by, '-publication_date'))
        
        # Pagination
        page = serializer.validated_data['page']
        page_size = serializer.validated_data['page_size']
        
        start = (page - 1) * page_size
        end = start + page_size
        
        total_count = publications.count()
        results = publications[start:end]
        
        results_serializer = PublicationListSerializer(
            results,
            many=True,
            context={'request': request}
        )
        
        return success_response({
            'publications': results_serializer.data,
            'total': total_count,
            'page': page,
            'page_size': page_size,
            'total_pages': (total_count + page_size - 1) // page_size
        })


# ==================== EXPORT ====================

class ExportProjectsAPIView(views.APIView):
    """
    Export projects to file.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        """
        POST /api/v1/research/export-projects/
        
        Export projects.
        """
        serializer = ExportProjectsSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Export failed",
                errors=serializer.errors
            )
        
        # Get projects
        project_ids = serializer.validated_data.get('project_ids', [])
        if project_ids:
            projects = ResearchProject.objects.filter(id__in=project_ids)
        else:
            projects = ResearchProject.objects.all()
        
        export_format = serializer.validated_data['format']
        include_metrics = serializer.validated_data['include_metrics']
        include_publications = serializer.validated_data['include_publications']
        
        if export_format == 'csv':
            return self._export_csv(projects, include_metrics)
        elif export_format == 'json':
            return self._export_json(projects, include_metrics, include_publications)
        else:
            return error_response("Format not supported")
    
    def _export_csv(self, projects, include_metrics):
        """Export to CSV."""
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Header
        header = [
            'ID', 'Title', 'Status', 'Research Area', 'PI',
            'Start Date', 'End Date', 'Funding Source', 'Views', 'Citations'
        ]
        
        if include_metrics:
            header.extend(['Publications', 'Datasets', 'Team Size'])
        
        writer.writerow(header)
        
        # Data
        for project in projects:
            row = [
                str(project.id),
                project.title,
                project.status,
                project.research_area.name if project.research_area else '',
                project.principal_investigator.username if project.principal_investigator else '',
                project.start_date,
                project.expected_end_date,
                project.funding_source,
                project.view_count,
                project.citation_count
            ]
            
            if include_metrics:
                try:
                    metrics = project.metrics
                    row.extend([
                        metrics.publications_count,
                        metrics.datasets_count,
                        metrics.team_size
                    ])
                except:
                    row.extend([0, 0, 0])
            
            writer.writerow(row)
        
        # Return CSV
        response = HttpResponse(output.getvalue(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="research_projects_export.csv"'
        
        return response
    
    def _export_json(self, projects, include_metrics, include_publications):
        """Export to JSON."""
        data = []
        
        for project in projects:
            item = {
                'id': str(project.id),
                'title': project.title,
                'abstract': project.abstract,
                'status': project.status,
                'start_date': str(project.start_date),
                'citations': project.citation_count
            }
            
            if include_metrics and hasattr(project, 'metrics'):
                metrics = project.metrics
                item['metrics'] = {
                    'publications': metrics.publications_count,
                    'datasets': metrics.datasets_count,
                    'team_size': metrics.team_size
                }
            
            if include_publications:
                pubs = project.publications.all()
                item['publications'] = [
                    {'title': p.title, 'doi': p.doi}
                    for p in pubs
                ]
            
            data.append(item)
        
        # Return JSON
        response = HttpResponse(
            json.dumps(data, indent=2),
            content_type='application/json'
        )
        response['Content-Disposition'] = 'attachment; filename="research_projects_export.json"'
        
        return response


# ==================== BULK OPERATIONS ====================

class BulkProjectOperationsAPIView(views.APIView):
    """
    Bulk operations on projects.
    """
    permission_classes = [IsAdminUser]
    
    def post(self, request):
        """
        POST /api/v1/research/bulk-project-operations/
        
        Perform bulk operations on projects.
        """
        serializer = BulkUpdateProjectsSerializer(data=request.data)
        
        if not serializer.is_valid():
            return error_response(
                "Bulk operation failed",
                errors=serializer.errors
            )
        
        project_ids = serializer.validated_data['project_ids']
        operation = serializer.validated_data['operation']
        
        projects = ResearchProject.objects.filter(id__in=project_ids)
        count = projects.count()
        
        if operation == 'publish':
            projects.update(status='published', visibility='public', published_at=timezone.now())
            return success_response(
                {'updated': count},
                f"{count} projects published"
            )
        
        elif operation == 'archive':
            projects.update(status='archived')
            return success_response(
                {'updated': count},
                f"{count} projects archived"
            )
        
        elif operation == 'change_status':
            new_status = serializer.validated_data.get('status')
            if not new_status:
                return error_response("status is required")
            
            projects.update(status=new_status)
            return success_response(
                {'updated': count},
                f"{count} projects updated"
            )
        
        else:
            return error_response(f"Unknown operation: {operation}")


# ==================== HEALTH CHECK ====================

class HealthCheckAPIView(views.APIView):
    """
    System health check.
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        """
        GET /api/v1/research/health/
        
        Check system health.
        """
        try:
            # Check database
            project_count = ResearchProject.objects.count()
            
            # Check cache
            cache.set('health_check', 'ok', 10)
            cache_ok = cache.get('health_check') == 'ok'
            
            health = {
                'status': 'healthy',
                'database': 'ok',
                'cache': 'ok' if cache_ok else 'degraded',
                'project_count': project_count,
                'timestamp': timezone.now().isoformat()
            }
            
            return success_response(health)
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return error_response(
                "System unhealthy",
                errors={'exception': str(e)},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
    