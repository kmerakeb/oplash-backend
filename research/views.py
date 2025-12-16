from django.shortcuts import render

# Create your views here.
# views.py

from django.shortcuts import render

def overview(request):
    return render(request, 'research/overview.html')

def projects(request):
    return render(request, 'research/projects.html')

def resources(request):
    return render(request, 'research/resources.html')

def papers(request):
    return render(request, 'research/papers.html')

def get_involved(request):
    return render(request, 'research/get_involved.html')

def partners(request):
    return render(request, 'research/partners.html')
def contributor_guidelines(request):
    return render(request, 'research/contributor_guidelines.html', {
       
    })
