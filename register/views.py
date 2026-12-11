import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Sum

from .models import MemberProfile, CommunionService, CommunionRecord, CommunionOffering
from .forms import MemberRegistrationForm
from .mpesa import initiate_stk_push


def register_user(request):
    """Creates a new User + MemberProfile and logs them in immediately."""
    if request.method == 'POST':
        form = MemberRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()

            MemberProfile.objects.create(
                user=user,
                district=form.cleaned_data['district'],
                phone_number=form.cleaned_data['phone_number'],
                card_number=form.cleaned_data['card_number'],
                role=form.cleaned_data['role'],
            )
            login(request, user)
            messages.success(request, "Account created! Welcome to e-Communion Register.")
            return redirect('dashboard')
    else:
        form = MemberRegistrationForm()
    return render(request, 'register/register.html', {'form': form})


@login_required
def dashboard(request):
    """Checks the user's role and redirects them to the matching dashboard."""
    profile = MemberProfile.objects.filter(user=request.user).first()
    if not profile:
        if request.user.is_staff or request.user.is_superuser:
            return redirect('/admin/')
        return redirect('register')

    if profile.role == 'elder':
        return redirect('elder_dashboard')
    return redirect('member_dashboard')



@login_required
def member_dashboard(request):
    """Handles 1-click communion check-in and shows the member's digital card."""
    profile = get_object_or_404(MemberProfile, user=request.user)
    active_service = CommunionService.objects.filter(is_active=True).first()

    already_checked_in = False
    if active_service:
        already_checked_in = CommunionRecord.objects.filter(
            member=profile, service=active_service
        ).exists()

    if request.method == 'POST' and 'checkin_submit' in request.POST:
        entered_code = request.POST.get('service_code', '').strip()
        if not active_service:
            messages.error(request, "No active Holy Communion service is open right now.")
        elif already_checked_in:
            messages.warning(request, "You have already signed the register for today's service.")
        elif entered_code != active_service.service_code:
            messages.error(request, "Wrong 4-digit service code. Please enter the code announced in church.")
        else:
            CommunionRecord.objects.create(
                member=profile,
                service=active_service,
                status='pending'
            )
            messages.success(request, "Communion attendance recorded! Pending verification by your District Elder.")
            return redirect('member_dashboard')

    records = CommunionRecord.objects.filter(member=profile)
    offerings = CommunionOffering.objects.filter(member=profile).order_by('-created_at')

    context = {
        'profile': profile,
        'active_service': active_service,
        'already_checked_in': already_checked_in,
        'records': records,
        'offerings': offerings,
    }
    return render(request, 'register/member_dashboard.html', context)


@login_required
def elder_dashboard(request):
    """Allows District Elders to verify check-ins with 1 click and track consistency."""
    elder_profile = get_object_or_404(MemberProfile, user=request.user, role='elder')
    district = elder_profile.district
    active_service = CommunionService.objects.filter(is_active=True).first()

    if request.method == 'POST' and 'verify_record_id' in request.POST:
        record_id = request.POST.get('verify_record_id')
        record = get_object_or_404(CommunionRecord, id=record_id, member__district=district)
        record.status = 'verified'
        record.verified_by = request.user
        record.verified_at = timezone.now()
        record.save()
        messages.success(request, f"Verified Holy Communion for {record.member.user.get_full_name()}.")
        return redirect('elder_dashboard')

    district_records = CommunionRecord.objects.filter(member__district=district)
    if active_service:
        district_records = district_records.filter(service=active_service)

    district_members = MemberProfile.objects.filter(district=district, role='member')
    total_district_offering = CommunionOffering.objects.filter(
        member__district=district, status='paid'
    ).aggregate(total=Sum('amount'))['total'] or 0

    context = {
        'elder_profile': elder_profile,
        'district': district,
        'active_service': active_service,
        'district_records': district_records,
        'district_members': district_members,
        'total_district_offering': total_district_offering,
    }
    return render(request, 'register/elder_dashboard.html', context)


@login_required
def send_communion_offering(request):
    print("=== STK PUSH VIEW HIT ===", request.method)
    if request.method == 'POST':
        profile = get_object_or_404(MemberProfile, user=request.user)
        active_service = CommunionService.objects.filter(is_active=True).first()
        phone = request.POST.get('phone_number', '').strip()
        amount = request.POST.get('amount', '0').strip()

        if phone.startswith('+'):
            phone = phone[1:]
        elif phone.startswith('0'):
            phone = '254' + phone[1:]

        try:
            response_data = initiate_stk_push(phone, amount)
            print("=== DARAJA RESPONSE ===", response_data)
            if response_data.get('ResponseCode') == '0':
                checkout_id = response_data.get('CheckoutRequestID', '')
                CommunionOffering.objects.create(
                    member=profile,
                    service=active_service,
                    phone_number=phone,
                    amount=amount,
                    checkout_request_id=checkout_id,
                    status='pending'
                )
                messages.success(request, f"M-Pesa prompt for KES {amount} sent to {phone}.")
            else:
                messages.error(request, f"Daraja error: {response_data}")
        except Exception as e:
            print("=== MPESA EXCEPTION ===", repr(e))
            messages.error(request, f"M-Pesa exception: {e}")

    return redirect('member_dashboard')




@csrf_exempt
def mpesa_callback(request):
    """Receives automatic payment confirmation JSON from Safaricom Daraja."""
    if request.method == 'POST':
        data = json.loads(request.body.decode('utf-8'))
        stk_callback = data.get('Body', {}).get('stkCallback', {})
        result_code = stk_callback.get('ResultCode')
        checkout_id = stk_callback.get('CheckoutRequestID')

        offering = CommunionOffering.objects.filter(checkout_request_id=checkout_id).first()
        if offering:
            if result_code == 0:
                items = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                receipt = next((i['Value'] for i in items if i['Name'] == 'MpesaReceiptNumber'), '')
                offering.status = 'paid'
                offering.mpesa_receipt_number = receipt
            else:
                offering.status = 'failed'
            offering.save()

        return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
    return JsonResponse({"error": "Invalid request"}, status=400)
