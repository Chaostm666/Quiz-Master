from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
import json
import math


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    total_points = models.IntegerField(default=0)
    quizzes_played = models.IntegerField(default=0)
    quizzes_created = models.IntegerField(default=0)
    level = models.IntegerField(default=1)
    badges = models.TextField(default='[]')
    
    def get_badges(self):
        return json.loads(self.badges)
    
    def add_badge(self, badge_name):
        badges = self.get_badges()
        if badge_name not in badges:
            badges.append(badge_name)
            self.badges = json.dumps(badges)
            self.save()
    
    def update_level(self):
        self.level = int(math.sqrt(self.total_points / 100)) + 1
        self.save()
    
    def __str__(self):
        return self.user.username


@receiver(post_save, sender=User)
def manage_user_profile(sender, instance, created, **kwargs):
    """
    Creates a Profile for every new User and ensures it's saved.
    """
    if created:
        Profile.objects.create(user=instance)
    else:
        # For existing users, ensure profile exists before saving
        Profile.objects.get_or_create(user=instance)
        instance.profile.save()

