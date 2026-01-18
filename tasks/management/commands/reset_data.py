from __future__ import annotations

import uuid
from typing import Any

from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction

from tasks.models import Organization, User, Task, Comment, PageView, UserRole, TaskStatus


class Command(BaseCommand):
    help = 'Resets the database with seed data (equivalent to Java DataResetService)'

    # Predefined UUIDs matching the Java seed data
    ORG1_ID = uuid.UUID('11111111-1111-1111-1111-111111111111')
    ORG2_ID = uuid.UUID('22222222-2222-2222-2222-222222222222')

    USER1_ID = uuid.UUID('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa')
    USER2_ID = uuid.UUID('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb')
    USER3_ID = uuid.UUID('cccccccc-cccc-cccc-cccc-cccccccccccc')
    USER4_ID = uuid.UUID('dddddddd-dddd-dddd-dddd-dddddddddddd')
    USER5_ID = uuid.UUID('eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee')

    TASK1_ID = uuid.UUID('11111111-aaaa-aaaa-aaaa-aaaaaaaaaaaa')
    TASK2_ID = uuid.UUID('22222222-aaaa-aaaa-aaaa-aaaaaaaaaaaa')
    TASK3_ID = uuid.UUID('33333333-aaaa-aaaa-aaaa-aaaaaaaaaaaa')
    TASK4_ID = uuid.UUID('44444444-aaaa-aaaa-aaaa-aaaaaaaaaaaa')
    TASK5_ID = uuid.UUID('55555555-aaaa-aaaa-aaaa-aaaaaaaaaaaa')
    TASK6_ID = uuid.UUID('66666666-aaaa-aaaa-aaaa-aaaaaaaaaaaa')

    COMMENT1_ID = uuid.UUID('11111111-cccc-cccc-cccc-cccccccccccc')
    COMMENT2_ID = uuid.UUID('22222222-cccc-cccc-cccc-cccccccccccc')
    COMMENT3_ID = uuid.UUID('33333333-cccc-cccc-cccc-cccccccccccc')
    COMMENT4_ID = uuid.UUID('44444444-cccc-cccc-cccc-cccccccccccc')
    COMMENT5_ID = uuid.UUID('55555555-cccc-cccc-cccc-cccccccccccc')
    COMMENT6_ID = uuid.UUID('66666666-cccc-cccc-cccc-cccccccccccc')
    COMMENT7_ID = uuid.UUID('77777777-cccc-cccc-cccc-cccccccccccc')

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write(self.style.WARNING('Starting database reset...'))

        # Delete all data
        self.stdout.write('Deleting existing data...')
        Comment.objects.all().delete()
        Task.objects.all().delete()
        User.objects.all().delete()
        Organization.objects.all().delete()
        PageView.objects.all().delete()

        # Create organizations
        self.stdout.write('Creating organizations...')
        org1 = Organization.objects.create(org_id=self.ORG1_ID, name='Acme Corporation')
        org2 = Organization.objects.create(org_id=self.ORG2_ID, name='Tech Startup Inc')

        # Create users (password: password123)
        self.stdout.write('Creating users...')
        users: list[User] = []

        user1 = User(
            user_id=self.USER1_ID,
            org=org1,
            name='Alice Admin',
            email='alice@acme.com',
            role=UserRole.ADMIN,
        )
        user1.set_password('password123')
        user1.save()
        users.append(user1)

        user2 = User(
            user_id=self.USER2_ID,
            org=org1,
            name='Bob Builder',
            email='bob@acme.com',
            role=UserRole.MEMBER,
        )
        user2.set_password('password123')
        user2.save()
        users.append(user2)

        user3 = User(
            user_id=self.USER3_ID,
            org=org1,
            name='Charlie Coder',
            email='charlie@acme.com',
            role=UserRole.MEMBER,
        )
        user3.set_password('password123')
        user3.save()
        users.append(user3)

        user4 = User(
            user_id=self.USER4_ID,
            org=org2,
            name='Diana Developer',
            email='diana@techstartup.com',
            role=UserRole.ADMIN,
        )
        user4.set_password('password123')
        user4.save()
        users.append(user4)

        user5 = User(
            user_id=self.USER5_ID,
            org=org2,
            name='Eve Engineer',
            email='eve@techstartup.com',
            role=UserRole.MEMBER,
        )
        user5.set_password('password123')
        user5.save()
        users.append(user5)

        # Create tasks
        self.stdout.write('Creating tasks...')
        task1 = Task.objects.create(
            task_id=self.TASK1_ID,
            org=org1,
            user_id_of_creator=user1,
            title='Implement user authentication',
            task_description='Add JWT-based authentication to the API',
            status=TaskStatus.IN_PROGRESS,
        )

        task2 = Task.objects.create(
            task_id=self.TASK2_ID,
            org=org1,
            user_id_of_creator=user2,
            title='Design database schema',
            task_description='Create ERD and implement database migrations',
            status=TaskStatus.CLOSED,
        )

        task3 = Task.objects.create(
            task_id=self.TASK3_ID,
            org=org1,
            user_id_of_creator=user3,
            title='Write API documentation',
            task_description='Document all REST endpoints using OpenAPI spec',
            status=TaskStatus.OPEN,
        )

        task4 = Task.objects.create(
            task_id=self.TASK4_ID,
            org=org1,
            user_id_of_creator=user1,
            title='Set up CI/CD pipeline',
            task_description='Configure GitHub Actions for automated testing and deployment',
            status=TaskStatus.OPEN,
        )

        task5 = Task.objects.create(
            task_id=self.TASK5_ID,
            org=org2,
            user_id_of_creator=user4,
            title='Build MVP landing page',
            task_description='Create a responsive landing page for the product launch',
            status=TaskStatus.IN_PROGRESS,
        )

        task6 = Task.objects.create(
            task_id=self.TASK6_ID,
            org=org2,
            user_id_of_creator=user5,
            title='Integrate payment gateway',
            task_description='Add Stripe integration for subscription billing',
            status=TaskStatus.OPEN,
        )

        # Create comments
        self.stdout.write('Creating comments...')
        Comment.objects.create(
            comment_id=self.COMMENT1_ID,
            parent_task=task1,
            parent_org=org1,
            user_id_of_creator=user2,
            body='I can help with the JWT implementation. Let me know if you need assistance.',
        )

        Comment.objects.create(
            comment_id=self.COMMENT2_ID,
            parent_task=task1,
            parent_org=org1,
            user_id_of_creator=user1,
            body='Thanks Bob! Can you review the token expiration logic?',
        )

        Comment.objects.create(
            comment_id=self.COMMENT3_ID,
            parent_task=task2,
            parent_org=org1,
            user_id_of_creator=user3,
            body='Great work on the schema! The normalization looks good.',
        )

        Comment.objects.create(
            comment_id=self.COMMENT4_ID,
            parent_task=task3,
            parent_org=org1,
            user_id_of_creator=user1,
            body='Please follow our standard documentation template.',
        )

        Comment.objects.create(
            comment_id=self.COMMENT5_ID,
            parent_task=task5,
            parent_org=org2,
            user_id_of_creator=user5,
            body='The design mockups look amazing! Ready to start implementation.',
        )

        Comment.objects.create(
            comment_id=self.COMMENT6_ID,
            parent_task=task5,
            parent_org=org2,
            user_id_of_creator=user4,
            body='Let\'s use Tailwind CSS for the styling.',
        )

        Comment.objects.create(
            comment_id=self.COMMENT7_ID,
            parent_task=task6,
            parent_org=org2,
            user_id_of_creator=user4,
            body='Make sure to use Stripe\'s test mode for development.',
        )

        self.stdout.write(self.style.SUCCESS('Database reset complete!'))
        self.stdout.write(f'Created: 2 organizations, 5 users, 6 tasks, 7 comments')
        self.stdout.write(self.style.NOTICE('All users have password: password123'))
