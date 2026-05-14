from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate, get_user_model
from .models import Task, TaskSubmission, Equipment, BorrowingRecord
from .serializers import (
    TaskSerializer, TaskSubmissionSerializer, EquipmentSerializer,
    BorrowingRecordSerializer, AdminTaskSerializer, AdminUserSerializer,
)
import cloudinary.uploader
import re
from datetime import date

User = get_user_model()

# PUBLIC
class PublicTaskListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        tasks = Task.objects.all().prefetch_related('assigned_to', 'submissions__submitted_by').order_by('-date_created')
        serializer = AdminTaskSerializer(tasks, many=True)
        return Response(serializer.data)

class PublicTaskDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, task_id):
        task = Task.objects.prefetch_related('assigned_to', 'submissions__submitted_by').get(id=task_id)
        serializer = AdminTaskSerializer(task)
        return Response(serializer.data)

class EquipmentListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        equipment = Equipment.objects.all()
        serializer = EquipmentSerializer(equipment, many=True)
        return Response(serializer.data)

# AUTH
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        user = authenticate(request, username=email, password=password)
        if user:
            refresh = RefreshToken.for_user(user)
            profile_photo_url = None
            if user.profile_photo:
                try:
                    profile_photo_url = user.profile_photo.url
                except Exception:
                    pass
            return Response({
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                    'id_number': user.id_number,
                    'phone_number': user.phone_number,
                    'date_joined': user.date_joined,
                    'barangay_role': user.barangay_role,
                    'profile_photo_url': profile_photo_url,
                }
            })
        return Response({'error': 'Invalid credentials'}, status=400)

# PERSONNEL
class MyTasksView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tasks = request.user.assigned_tasks.all().prefetch_related('assigned_to', 'submissions__submitted_by')
        serializer = AdminTaskSerializer(tasks, many=True)
        return Response(serializer.data)

class MySubmissionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        submissions = TaskSubmission.objects.filter(submitted_by=request.user).order_by('-submitted_time')
        serializer = TaskSubmissionSerializer(submissions, many=True)
        return Response(serializer.data)

class SubmitProofView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        try:
            task = Task.objects.get(id=task_id)
        except Task.DoesNotExist:
            return Response({'error': 'Task not found'}, status=404)

        # Only assigned staff may submit
        if not task.assigned_to.filter(id=request.user.id).exists():
            return Response({'error': 'You are not assigned to this task'}, status=403)

        image = request.FILES.get('image')
        if not image:
            return Response({'error': 'Photo is required'}, status=400)

        allowed_types = ['image/jpeg', 'image/png', 'image/jpg', 'image/heic', 'image/heif']
        if image.content_type not in allowed_types:
            return Response({'error': 'Only JPEG, PNG and HEIC images are allowed'}, status=400)

        latitude = request.data.get('latitude')
        longitude = request.data.get('longitude')

        # Build a clean folder path:
        # barangay/staff/{LastName_FirstName}/{task-slug}/{YYYY-MM-DD}/
        staff_name = f"{request.user.last_name}_{request.user.first_name}"
        task_slug = re.sub(r'[^a-zA-Z0-9]+', '-', task.name).strip('-').lower()
        folder = f"barangay/staff/{staff_name}/{task_slug}/{date.today()}"

        upload_result = cloudinary.uploader.upload(
            image,
            folder=folder,
            resource_type='image',
        )

        submission = TaskSubmission(
            task=task,
            submitted_by=request.user,
            latitude=latitude,
            longitude=longitude,
        )
        submission.image = upload_result['public_id']

        # Only validation tasks go through the OCR scheduler
        if task.task_type == 'validation':
            submission.validation_status = 'pending'

        submission.save()
        serializer = TaskSubmissionSerializer(submission)
        return Response(serializer.data, status=201)
    
class BorrowingListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from .models import BorrowingRecord
        from .serializers import BorrowingRecordSerializer
        records = BorrowingRecord.objects.all().order_by('-borrowed_date')
        serializer = BorrowingRecordSerializer(records, many=True)
        return Response(serializer.data)
    
class ReportTaskView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        from .models import TaskReport
        from .serializers import TaskReportSerializer
        task = Task.objects.get(id=task_id)
        report = TaskReport.objects.create(
            task=task,
            reported_by=request.user,
            reason=request.data.get('reason'),
            details=request.data.get('details', ''),
        )
        serializer = TaskReportSerializer(report)
        return Response(serializer.data)


# ─── ADMIN ENDPOINTS ──────────────────────────────────────────────────────────

class AdminTaskListCreateView(APIView):
    """GET: public list with submissions. POST: admin creates task."""

    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get(self, request):
        tasks = Task.objects.all().prefetch_related('assigned_to', 'submissions__submitted_by')
        serializer = AdminTaskSerializer(tasks, many=True)
        return Response(serializer.data)

    def post(self, request):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        data = request.data
        task = Task(
            name=data.get('name', ''),
            description=data.get('description', ''),
            task_type=data.get('task_type', 'validation'),
            total_items=int(data.get('total_items', 1)),
            due_date=data.get('due_date') or None,
            location=data.get('location', ''),
            latitude=data.get('latitude') or None,
            longitude=data.get('longitude') or None,
        )
        task.save()
        assigned_to_ids = data.get('assigned_to', [])
        if assigned_to_ids:
            task.assigned_to.set(assigned_to_ids)
            # send push notification to each assigned user
            from .push_utils import send_push
            for uid in assigned_to_ids:
                try:
                    assignee = User.objects.get(id=uid)
                    send_push(
                        assignee,
                        title='New Task Assigned',
                        body=f'You have been assigned: {task.name}',
                        url='/staff/dashboard',
                    )
                except Exception:
                    pass
        serializer = AdminTaskSerializer(task)
        return Response(serializer.data, status=201)


class AdminTaskDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, task_id):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        try:
            task = Task.objects.get(id=task_id)
        except Task.DoesNotExist:
            return Response({'detail': 'Task not found.'}, status=404)
        task.delete()
        return Response(status=204)


class AdminTaskApproveView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        try:
            task = Task.objects.get(id=task_id)
        except Task.DoesNotExist:
            return Response({'detail': 'Task not found.'}, status=404)

        if task.task_type == 'validation':
            task.submissions.filter(validation_status='pending').update(validation_status='approved')
            task.refresh_from_db()
            new_status = task.calculate_status()
        else:
            new_status = 'completed'

        Task.objects.filter(id=task_id).update(status=new_status)
        task.refresh_from_db()
        serializer = AdminTaskSerializer(task)
        return Response(serializer.data)


class AdminTaskRejectView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        try:
            task = Task.objects.get(id=task_id)
        except Task.DoesNotExist:
            return Response({'detail': 'Task not found.'}, status=404)

        reason = request.data.get('reason', '')
        task.submissions.filter(validation_status='pending').update(
            validation_status='rejected',
            rejection_reason=reason,
        )
        Task.objects.filter(id=task_id).update(status='failed')
        task.refresh_from_db()
        serializer = AdminTaskSerializer(task)
        return Response(serializer.data)


class AdminUserListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        users = User.objects.all().order_by('last_name', 'first_name')
        serializer = AdminUserSerializer(users, many=True)
        return Response(serializer.data)

    def post(self, request):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        data = request.data
        if User.objects.filter(email=data.get('email', '')).exists():
            return Response({'detail': 'A user with this email already exists.'}, status=400)
        user = User.objects.create_user(
            email=data['email'],
            password=data['password'],
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            id_number=data.get('id_number', ''),
            phone_number=data.get('phone_number', ''),
            barangay_role=data.get('barangay_role', ''),
        )
        serializer = AdminUserSerializer(user)
        return Response(serializer.data, status=201)


class AdminReportsListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        from .models import TaskReport
        from .serializers import TaskReportSerializer
        reports = TaskReport.objects.all().select_related('reported_by').order_by('-reported_at')
        serializer = TaskReportSerializer(reports, many=True)
        return Response(serializer.data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        old_password = request.data.get('old_password', '')
        new_password = request.data.get('new_password', '')
        if not user.check_password(old_password):
            return Response({'detail': 'Current password is incorrect.'}, status=400)
        user.set_password(new_password)
        user.save()
        return Response({'detail': 'Password changed successfully.'})


class ProfileUpdateView(APIView):
    """PATCH: logged-in user updates their own barangay_role and/or profile_photo."""
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        user = request.user
        if 'barangay_role' in request.data:
            user.barangay_role = request.data['barangay_role']
        photo = request.FILES.get('profile_photo')
        photo_url = None
        if photo:
            upload_result = cloudinary.uploader.upload(
                photo,
                folder='barangay/profiles',
                resource_type='image',
            )
            user.profile_photo = upload_result['public_id']
            photo_url = upload_result.get('secure_url')
        user.save()
        from .serializers import AdminUserSerializer
        serializer = AdminUserSerializer(user)
        data = serializer.data
        # Use the URL straight from Cloudinary's upload response so the
        # in-memory CloudinaryField doesn't have to resolve itself.
        if photo_url:
            data['profile_photo_url'] = photo_url
        return Response(data)


class AdminUserUpdateView(APIView):
    """PATCH: admin updates a specific user's barangay_role."""
    permission_classes = [IsAuthenticated]

    def patch(self, request, user_id):
        if not request.user.is_staff:
            return Response({'detail': 'Permission denied.'}, status=403)
        try:
            target = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=404)
        if 'barangay_role' in request.data:
            target.barangay_role = request.data['barangay_role']
        target.save()
        from .serializers import AdminUserSerializer
        serializer = AdminUserSerializer(target)
        return Response(serializer.data)

class VAPIDPublicKeyView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        from django.conf import settings
        return Response({'public_key': settings.VAPID_PUBLIC_KEY})


class PushSubscriptionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        from .models import PushSubscription
        endpoint = request.data.get('endpoint')
        keys = request.data.get('keys', {})
        p256dh = keys.get('p256dh')
        auth = keys.get('auth')
        if not all([endpoint, p256dh, auth]):
            return Response({'error': 'Invalid subscription data'}, status=400)
        PushSubscription.objects.update_or_create(
            endpoint=endpoint,
            defaults={'user': request.user, 'p256dh': p256dh, 'auth': auth},
        )
        return Response({'status': 'subscribed'})

    def delete(self, request):
        from .models import PushSubscription
        endpoint = request.data.get('endpoint')
        if endpoint:
            PushSubscription.objects.filter(endpoint=endpoint, user=request.user).delete()
        return Response({'status': 'unsubscribed'})
