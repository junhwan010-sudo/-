from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

def num_field(label):
      """로또 번호 필드: 1~45 사이 정수만 허용."""
      return models.PositiveSmallIntegerField(
          label,
          validators=[MinValueValidator(1), MaxValueValidator(45)],
      )


class Round(models.Model):
      STATUS_OPEN = 'open'
      STATUS_CLOSED = 'closed'
      STATUS_CHOICES = (
          (STATUS_OPEN, '판매중'),
          (STATUS_CLOSED, '추첨완료'),
      )

      round_no = models.PositiveIntegerField('회차', unique=True)
      draw_date = models.DateTimeField('추첨 예정일')
      status = models.CharField(
          '상태', max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN
      )
      created_at = models.DateTimeField('생성일', auto_now_add=True)

      class Meta:
          ordering = ['-round_no']
          verbose_name = '회차'
          verbose_name_plural = '회차 목록'

      def __str__(self):
          return f'{self.round_no}회 ({self.get_status_display()})'

      @property
      def is_open(self):
          return self.status == self.STATUS_OPEN

      @property
      def has_winning(self):
          return hasattr(self, 'winning')


class Ticket(models.Model):
      METHOD_MANUAL = 'manual'
      METHOD_AUTO = 'auto'
      METHOD_CHOICES = (
          (METHOD_MANUAL, '수동'),
          (METHOD_AUTO, '자동'),
      )

      user = models.ForeignKey(
          settings.AUTH_USER_MODEL,
          on_delete=models.CASCADE,
          related_name='tickets',
          verbose_name='구매자',
      )
      round = models.ForeignKey(
          Round,
          on_delete=models.CASCADE,
          related_name='tickets',
          verbose_name='회차',
      )
      n1 = num_field('번호1')
      n2 = num_field('번호2')
      n3 = num_field('번호3')
      n4 = num_field('번호4')
      n5 = num_field('번호5')
      n6 = num_field('번호6')
      method = models.CharField(
          '구매방식', max_length=10, choices=METHOD_CHOICES,
  default=METHOD_AUTO
      )
      price = models.PositiveIntegerField('금액(원)', default=1000)
      purchased_at = models.DateTimeField('구매 시각', default=timezone.now)

      class Meta:
          ordering = ['-purchased_at']
          verbose_name = '구매내역'
          verbose_name_plural = '구매내역'

      def numbers(self):
          return [self.n1, self.n2, self.n3, self.n4, self.n5, self.n6]

      def numbers_str(self):
          return ', '.join(f'{n:02d}' for n in self.numbers())

      def rank_for(self, winning):
          """winning(WinningNumber)에 대한 등수를 반환. 미당첨은 None."""
          if winning is None:
              return None
          win_set = set(winning.numbers())
          my_set = set(self.numbers())
          matched = len(win_set & my_set)
          bonus_hit = winning.bonus in my_set
          if matched == 6:
              return 1
          if matched == 5 and bonus_hit:
              return 2
          if matched == 5:
              return 3
          if matched == 4:
              return 4
          if matched == 3:
              return 5
          return None

      def __str__(self):
          return f'[{self.round.round_no}회] {self.user} -{self.numbers_str()}'


class WinningNumber(models.Model):
      round = models.OneToOneField(
          Round,
          on_delete=models.CASCADE,
          related_name='winning',
          verbose_name='회차',
      )
      n1 = num_field('당첨번호1')
      n2 = num_field('당첨번호2')
      n3 = num_field('당첨번호3')
      n4 = num_field('당첨번호4')
      n5 = num_field('당첨번호5')
      n6 = num_field('당첨번호6')
      bonus = num_field('보너스')
      drawn_at = models.DateTimeField('추첨 시각', default=timezone.now)

      class Meta:
          verbose_name = '당첨번호'
          verbose_name_plural = '당첨번호'

      def numbers(self):
          return [self.n1, self.n2, self.n3, self.n4, self.n5, self.n6]

      def numbers_str(self):
          return ', '.join(f'{n:02d}' for n in self.numbers())

      def __str__(self):
          return f'[{self.round.round_no}회] {self.numbers_str()} +{self.bonus:02d}'