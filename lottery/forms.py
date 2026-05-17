import random

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Ticket

NUM_MIN = 1
NUM_MAX = 45
NUM_COUNT = 6


class SignUpForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'password1', 'password2')


def _validate_unique_in_range(nums):
    if len(set(nums)) != len(nums):
        raise forms.ValidationError('번호는 중복될 수 없습니다.')
    for n in nums:
        if n < NUM_MIN or n > NUM_MAX:
            raise forms.ValidationError(
                f'번호는 {NUM_MIN}~{NUM_MAX} 범위여야 합니다.'
            )


class PurchaseForm(forms.Form):
    METHOD_CHOICES = (
        (Ticket.METHOD_AUTO, '자동'),
        (Ticket.METHOD_MANUAL, '수동'),
    )
    
    method = forms.ChoiceField(
        label='구매방식', choices=METHOD_CHOICES,
        widget=forms.RadioSelect, initial=Ticket.METHOD_AUTO,
    )
    n1 = forms.IntegerField(label='번호1', min_value=NUM_MIN, max_value=NUM_MAX, required=False)
    n2 = forms.IntegerField(label='번호2', min_value=NUM_MIN, max_value=NUM_MAX, required=False)
    n3 = forms.IntegerField(label='번호3', min_value=NUM_MIN, max_value=NUM_MAX, required=False)
    n4 = forms.IntegerField(label='번호4', min_value=NUM_MIN, max_value=NUM_MAX, required=False)
    n5 = forms.IntegerField(label='번호5', min_value=NUM_MIN, max_value=NUM_MAX, required=False)
    n6 = forms.IntegerField(label='번호6', min_value=NUM_MIN, max_value=NUM_MAX, required=False)

    def clean(self):
        """폼 전체 검증. 자동이면 랜덤 6개, 수동이면 중복·범위 체크."""
        cleaned = super().clean()
        method = cleaned.get('method')
        if method == Ticket.METHOD_MANUAL:
            nums = [cleaned.get(f'n{i}') for i in range(1, 7)]
            if any(n is None for n in nums):
                raise forms.ValidationError('수동 구매 시 번호 6개를 모두 입력해야 합니다.')
            _validate_unique_in_range(nums)
            cleaned['numbers'] = sorted(nums)
        else:
            cleaned['numbers'] = sorted(random.sample(range(NUM_MIN, NUM_MAX + 1), NUM_COUNT))
        return cleaned
    
def generate_winning_numbers():
    """1~45 중 7개 추첨 → 앞 6개 정렬 + 보너스 1개"""
    picks = random.sample(range(NUM_MIN, NUM_MAX + 1), NUM_COUNT + 1)
    main = sorted(picks[:NUM_COUNT])
    bonus = picks[NUM_COUNT]
    return main, bonus