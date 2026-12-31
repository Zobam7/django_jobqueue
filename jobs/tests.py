from django.conf import settings
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Job
from rest_framework.authtoken.models import Token
from django.contrib.auth import get_user_model

User = get_user_model()
url = '/api/jobs/'

class JobSubmitTests(APITestCase):
  def setUp(self):
    self.user = User.objects.create_user(username="submitter")
    self.client.force_authenticate(user=self.user)
    
  def test_valid_submit_creates_queued_job(self):
    response = self.client.post(
      '/api/jobs/',
      {'job_type': 'mock_task', 'payload': {'seconds': 2}},
      format='json',
    )
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    job = Job.objects.get(pk=response.data['id'])
    self.assertEqual(job.status, Job.JOB_STATES.QUEUED)
    
  def test_create_job_with_status_and_retries_creates_queued_job_with_zero_retires(self):
    response = self.client.post(
      '/api/jobs/',
      {'job_type': 'mock_task', 'payload': {'seconds': 2}, 'status': 'completed', 'retries': 99},
      format='json',
    )
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    job = Job.objects.get(pk=response.data['id'])
    self.assertEqual(job.status, Job.JOB_STATES.QUEUED)
    self.assertEqual(job.retries, 0)
    
  def test_create_job_without_job_type_returns_400(self):
    response = self.client.post(
      '/api/jobs/',
      {'payload': {'seconds': 2}},
      format='json',
    )
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_create_job_with_unknown_job_type_returns_400(self):
    response = self.client.post(
      '/api/jobs/',
      {'payload': {'seconds': 2}, 'job_type': 'rm_rf'},
      format='json',
    )
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_get_job_returns_200(self):
    new_job = self.client.post(
      '/api/jobs/',
      {'job_type': 'mock_task', 'payload': {'seconds': 2}},
      format='json',
    )
    id = new_job.data['id']
    response = self.client.get(
      f'/api/jobs/{id}/'
    )
    self.assertEqual(response.status_code, status.HTTP_200_OK)
    self.assertEqual(response.data['status'], Job.JOB_STATES.QUEUED)
    
  def test_get_job_with_unknown_uuid_returns_404(self):
    response = self.client.get(
      '/api/jobs/4edc71cb-3fb8-4abc-bbbf-0a433b486c27/'
    )
    self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
  def test_get_job_with_malformed_uuid_returns_404(self):
    response = self.client.get(
      '/api/jobs/abc/'
    )
    self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
  def test_payload_round_trips_exactly(self):
    payload = {
      'seconds': 2,
      'recipients': ['a@example.com', 'b@example.com'],
      'options': {'urgent': True, 'note': None},
    }
    response = self.client.post(
      '/api/jobs/', {'job_type': 'mock_task', 'payload': payload}, format='json'
    )
    job = Job.objects.get(pk=response.data['id'])
    self.assertEqual(job.payload, payload)
    
  def test_create_job_with_string_payload_fails(self):
    response = self.client.post(
      '/api/jobs/', {'job_type': 'mock_task', 'payload': 'hello'}, format='json'
    )
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_create_job_with_list_payload_fails(self):
    response = self.client.post(
      '/api/jobs/', {'job_type': 'mock_task', 'payload': [1,2,3]}, format='json'
    )
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_create_job_with_large_payload_fails(self):
    large_dict = {"data": "a" * settings.MAX_BYTES}
    response = self.client.post(
      '/api/jobs/', {'job_type': 'mock_task', 'payload': large_dict}, format='json'
    )
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_create_job_with_payload_just_under_limit_is_accepted(self):
    size = settings.MAX_BYTES - 15
    large_dict = {"data": "a" * size}
    response = self.client.post(
      '/api/jobs/', {'job_type': 'mock_task', 'payload': large_dict}, format='json'
    )
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    
  def test_create_job_with_payload_at_the_limit_fails(self):
    size = settings.MAX_BYTES - 12
    large_dict = {"data": "a" * size}
    response = self.client.post(
      '/api/jobs/', {'job_type': 'mock_task', 'payload': large_dict}, format='json'
    )
    self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
  def test_create_job_with_missing_payload_passes(self):
    response = self.client.post(
      '/api/jobs/', {'job_type': 'mock_task'}, format='json'
    )
    self.assertEqual(response.status_code, status.HTTP_201_CREATED)
    job = Job.objects.get(pk=response.data['id'])
    self.assertEqual(job.status, Job.JOB_STATES.QUEUED)
    self.assertEqual(job.payload, {})
    
class AuthTests(APITestCase):
  def test_valid_token_grants_access(self):
    user = User.objects.create_user(username="user1")
    token = Token.objects.create(user=user)
    body = {"job_type":"mock_task","payload":{"test":"lock"}}
    self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    res = self.client.post(url, body, format="json")
    self.assertEqual(res.status_code, status.HTTP_201_CREATED)
    
  def test_no_token_revokes_access(self):
    body = {"job_type":"mock_task","payload":{"test":"lock"}}
    res = self.client.post(url, body, format="json")
    self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
    
  def test_invalid_token_revokes_access(self):
    body = {"job_type":"mock_task","payload":{"test":"lock"}}
    self.client.credentials(HTTP_AUTHORIZATION=f"Token 123456677")
    res = self.client.post(url, body, format="json")
    self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)
  
  def test_user_can_view_only_their_jobs(self):
    user_1 = User.objects.create_user(username="user1")
    token_1 = Token.objects.create(user=user_1)
    body = {"job_type":"mock_task","payload":{"test":"lock"}}
    self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_1.key}")
    res = self.client.post(url, body, format="json")
    data = res.json()
    
    res_1 = self.client.get(f"{url}{data['id']}/")
    self.assertEqual(res_1.status_code, status.HTTP_200_OK)

    user_2 = User.objects.create_user(username="user2")
    token_2 = Token.objects.create(user=user_2)
    self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_2.key}")
    res_2 = self.client.get(f"{url}{data['id']}/")
    self.assertEqual(res_2.status_code, status.HTTP_404_NOT_FOUND)
    
  def test_owner_in_request_body_is_not_used(self):
    user_1 = User.objects.create_user(username="user1")
    user_2 = User.objects.create_user(username="user2")
    token_1 = Token.objects.create(user=user_1)
    self.client.credentials(HTTP_AUTHORIZATION=f"Token {token_1.key}")
    res = self.client.post(url, {"job_type": "mock_task", "payload": {}, "owner": user_2.id}, format="json")
    self.assertFalse(Job.objects.filter(owner=user_2).exists())
    
  def test_job_creation_is_logged_with_owner(self):
    with self.assertLogs("jobs", level="INFO") as logs:
      user = User.objects.create_user(username="user1")
      token = Token.objects.create(user=user)
      body = {"job_type":"mock_task","payload":{"test":"lock"}}
      self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
      self.client.post(url, body, format="json")
    self.assertIn(f"owner={user.id}", logs.output[0])