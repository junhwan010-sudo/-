from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum        
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone


from .forms import PurchaseForm, SignUpForm, generate_winning_numbers
from .models import Round, Ticket, WinningNumber
PRIZE_BY_RANK = {
    1: '1등 (6개 일치)',
    2: '2등 (5개 + 보너스)',
    3: '3등 (5개 일치)',
    4: '4등 (4개 일치)',
    5: '5등 (3개 일치)',
}

def _current_open_round():
    return Round.objects.filter(status=Round.STATUS_OPEN).order_by('round_no').first()


def index(request):
    current = _current_open_round()
    latest_winning = WinningNumber.objects.select_related('round').order_by(
        '-round__round_no'
    ).first()
    return render(request, 'lottery/index.html', {
        'current_round': current,
        'latest_winning': latest_winning,
    })


def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '회원가입이 완료되었습니다.')
            return redirect('lottery:index')
    else:
        form = SignUpForm()
    return render(request, 'registration/signup.html', {'form': form})


@login_required                                                   
def purchase(request):
    current = _current_open_round()
    if current is None:
        messages.error(request, '현재 판매중인 회차가 없습니다. 관리자에게 문의하세요.')
        return redirect('lottery:index')

    if request.method == 'POST':
        
        form = PurchaseForm(request.POST)
        if form.is_valid():
            nums = form.cleaned_data['numbers']
            
            ticket = Ticket.objects.create(
                user=request.user,
                round=current,
                n1=nums[0], n2=nums[1], n3=nums[2],
                n4=nums[3], n5=nums[4], n6=nums[5],
                method=form.cleaned_data['method'],
            )
            messages.success(
                request,
                f'{current.round_no}회 구매 완료: {ticket.numbers_str()}'
            )
            return redirect('lottery:my_tickets')   
    else:
        
        form = PurchaseForm()

    return render(request, 'lottery/purchase.html', {
        'form': form, 'current_round': current,
    })
    
@login_required
def my_tickets(request):
    tickets = Ticket.objects.filter(user=request.user).select_related(
        'round', 'round__winning'
    ).order_by('-purchased_at')

    rows = []
    for t in tickets:
        winning = t.round.winning if t.round.has_winning else None
        rank = t.rank_for(winning) if winning else None
        rows.append({
            'ticket': t,
            'winning': winning,
            'rank': rank,
            'rank_label': PRIZE_BY_RANK.get(rank, '미당첨' if winning else '추첨 전'),
        })
    return render(request, 'lottery/my_tickets.html', {'rows': rows})


@login_required
def check_winning(request, round_no=None):
    if round_no is None:
        winning = WinningNumber.objects.select_related('round').order_by(
            '-round__round_no'
        ).first()
    else:
        winning = WinningNumber.objects.select_related('round').filter(
            round__round_no=round_no
        ).first()

    user_results = []
    if winning is not None:
        tickets = Ticket.objects.filter(
            user=request.user, round=winning.round
        )
        for t in tickets:
            rank = t.rank_for(winning)
            user_results.append({
                'ticket': t,
                'rank': rank,
                'rank_label': PRIZE_BY_RANK.get(rank, '미당첨'),
            })

    all_winnings = WinningNumber.objects.select_related('round').order_by(
        '-round__round_no'
    )[:20]

    return render(request, 'lottery/check_winning.html', {
        'winning': winning,
        'user_results': user_results,
        'all_winnings': all_winnings,
    })

def _is_staff(user):
    return user.is_active and user.is_staff


@user_passes_test(_is_staff)
def admin_dashboard(request):
    open_round = _current_open_round()
    total_tickets = Ticket.objects.count()
    # 🟡 aggregate(Sum) — SQL의 SUM 한 줄로
    total_sales = Ticket.objects.aggregate(s=Sum('price'))['s'] or 0
    # 🟡 annotate(Count) — 회차별 티켓 수를 가상 컬럼으로
    rounds = Round.objects.annotate(
        ticket_count=Count('tickets')
    ).order_by('-round_no')[:10]
    return render(request, 'lottery/admin_dashboard.html', {
        'open_round': open_round,
        'total_tickets': total_tickets,
        'total_sales': total_sales,
        'rounds': rounds,
    })


@user_passes_test(_is_staff)
def admin_create_round(request):
    if request.method == 'POST':
        last = Round.objects.order_by('-round_no').first()
        next_no = (last.round_no + 1) if last else 1
        draw_date = timezone.now() + timezone.timedelta(days=7)
        Round.objects.create(round_no=next_no, draw_date=draw_date)
        messages.success(request, f'{next_no}회차가 생성되었습니다.')
    return redirect('lottery:admin_dashboard')


@user_passes_test(_is_staff)
def admin_sales(request, round_no):
    # 🟢 수업 p.76 get_object_or_404 그대로
    rnd = get_object_or_404(Round, round_no=round_no)
    tickets = rnd.tickets.select_related('user').order_by('-purchased_at')
    total_sales = tickets.aggregate(s=Sum('price'))['s'] or 0

    return render(request, 'lottery/admin_sales.html', {
        'round': rnd,
        'tickets': tickets,
        'total_sales': total_sales,
        'ticket_count': tickets.count(),
    })


@user_passes_test(_is_staff)
def admin_draw(request, round_no):
    """회차 추첨 실행. 이미 추첨된 회차는 거부. 수업 p.84 POST→처리→redirect 패턴."""
    rnd = get_object_or_404(Round, round_no=round_no)
    if rnd.has_winning:
        messages.warning(request, f'{rnd.round_no}회는 이미 추첨이 완료되었습니다.')
        return redirect('lottery:admin_results', round_no=rnd.round_no)

    if request.method == 'POST':
        main, bonus = generate_winning_numbers()
        WinningNumber.objects.create(
            round=rnd,
            n1=main[0], n2=main[1], n3=main[2],
            n4=main[3], n5=main[4], n6=main[5],
            bonus=bonus,
        )
        rnd.status = Round.STATUS_CLOSED
        rnd.save()
        messages.success(
            request,
            f'{rnd.round_no}회 추첨 완료: '
            + ', '.join(f'{n:02d}' for n in main)
            + f' + {bonus:02d}'
        )
        return redirect('lottery:admin_results', round_no=rnd.round_no)

    return render(request, 'lottery/admin_draw.html', {'round': rnd})


@user_passes_test(_is_staff)
def admin_results(request, round_no):
    rnd = get_object_or_404(Round, round_no=round_no)
    winning = rnd.winning if rnd.has_winning else None

    winners_by_rank = {1: [], 2: [], 3: [], 4: [], 5: []}

    if winning is not None:
        for t in rnd.tickets.select_related('user'):
            rank = t.rank_for(winning)
            if rank in winners_by_rank:
                winners_by_rank[rank].append(t)

    rank_rows = [
        {
            'rank': r,
            'label': PRIZE_BY_RANK[r],
            'winners': winners_by_rank[r],
        }
        for r in (1, 2, 3, 4, 5)
    ]

    return render(request, 'lottery/admin_results.html', {
        'round': rnd,
        'winning': winning,
        'rank_rows': rank_rows,
    })