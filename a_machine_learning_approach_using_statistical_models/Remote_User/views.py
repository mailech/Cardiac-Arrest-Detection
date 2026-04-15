from django.db.models import Count, Q
from django.shortcuts import render, redirect, get_object_or_404
import datetime
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

# Create your views here.
from Remote_User.models import ClientRegister_Model, cardiac_arrest_prediction, detection_ratio, detection_accuracy

def login(request):
    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')
        print(f"Login attempt: username={username}, password={password}")
        try:
            enter = ClientRegister_Model.objects.filter(username=username, password=password).first()
            if enter:
                request.session["userid"] = enter.id
                print(f"Login successful for {username}")
                return redirect('ViewYourProfile')
            else:
                print(f"Login failed: User {username} not found or password incorrect")
                return render(request, 'RUser/login.html', {'error': 'Invalid username or password'})
        except Exception as e:
            print(f"Login error: {e}")
            return render(request, 'RUser/login.html', {'error': f'System Error: {str(e)}'})

    return render(request, 'RUser/login.html')

def Add_DataSet_Details(request):
    return render(request, 'RUser/Add_DataSet_Details.html', {"excel_data": ''})

def Register1(request):
    if request.method == "POST":
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phoneno = request.POST.get('phoneno')
        country = request.POST.get('country')
        state = request.POST.get('state')
        city = request.POST.get('city')
        ClientRegister_Model.objects.create(username=username, email=email, password=password, phoneno=phoneno,
                                            country=country, state=state, city=city)

        return render(request, 'RUser/Register1.html')
    else:
        return render(request,'RUser/Register1.html')

def ViewYourProfile(request):
    if 'userid' not in request.session:
        return redirect('login')
    userid = request.session['userid']
    obj = ClientRegister_Model.objects.get(id=userid)
    return render(request, 'RUser/ViewYourProfile.html', {'object': obj})

def Predict_Cardiac_Arrest_Type(request):
    if request.method == "POST":
        features = {
            'Fid': request.POST.get('Fid'),
            'Age_In_Days': request.POST.get('Age_In_Days'),
            'Sex': request.POST.get('Sex'),
            'ChestPainType': request.POST.get('ChestPainType'),
            'RestingBP': request.POST.get('RestingBP'),
            'RestingECG': request.POST.get('RestingECG'),
            'MaxHR': request.POST.get('MaxHR'),
            'ExerciseAngina': request.POST.get('ExerciseAngina'),
            'Oldpeak': request.POST.get('Oldpeak'),
            'ST_Slope': request.POST.get('ST_Slope'),
            'slp': request.POST.get('slp'),
            'caa': request.POST.get('caa'),
            'thall': request.POST.get('thall'),
        }

        # Check if any required field is empty
        if not all(features.values()):
             return render(request, 'RUser/Predict_Cardiac_Arrest_Type.html', {'error': 'All fields are required!'})

        try:
            # Load and preprocess dataset
            data = pd.read_csv("Datasets.csv", encoding='latin-1')
            data['Results'] = data['HeartDisease'].apply(lambda x: 1 if x == 1 else 0)

            # Preprocessing categorical columns
            categorical_cols = ['Sex', 'ChestPainType', 'RestingECG', 'ExerciseAngina', 'ST_Slope', 'Fid']
            
            encoders = {}
            for col in categorical_cols:
                encoders[col] = LabelEncoder()
                data[col] = encoders[col].fit_transform(data[col].astype(str))

            X = data[categorical_cols + ['Age_In_Days', 'RestingBP', 'MaxHR', 'Oldpeak', 'slp', 'caa', 'thall']]
            y = data['Results']

            # Use faster RandomForest for real-time prediction
            classifier = RandomForestClassifier(n_estimators=50, random_state=42)
            classifier.fit(X, y)

            # Prepare user input for prediction
            user_data = pd.DataFrame([features])
            for col in categorical_cols:
                try:
                    user_data[col] = encoders[col].transform(user_data[col].astype(str))
                except:
                    user_data[col] = 0 

            prediction = classifier.predict(user_data[X.columns])
            val = 'Cardiac Arrest Found' if prediction[0] == 1 else 'No Cardiac Arrest Found'

            # Get Detailed Reasoning
            importances = classifier.feature_importances_
            feature_names = X.columns
            importance_map = dict(zip(feature_names, importances))
            
            # Sort features by importance
            sorted_features = sorted(importance_map.items(), key=lambda x: x[1], reverse=True)
            
            # Create a reasoning list based on top 3 most important features for this model
            reasons = []
            for feature, weight in sorted_features[:4]:
                user_val = features.get(feature, "N/A")
                reasons.append({
                    'name': feature,
                    'value': user_val,
                    'impact': f"{weight*100:.1f}%"
                })

            # Log prediction to database
            cardiac_arrest_prediction.objects.create(**features, Prediction=val)

            return render(request, 'RUser/Predict_Cardiac_Arrest_Type.html', {
                'objs': val, 
                'user_input': features,
                'reasons': reasons
            })
        except Exception as e:
            print(f"Prediction Error: {e}")
            return render(request, 'RUser/Predict_Cardiac_Arrest_Type.html', {'error': f"Error: {str(e)}"})
    
    return render(request, 'RUser/Predict_Cardiac_Arrest_Type.html')
    
    return render(request, 'RUser/Predict_Cardiac_Arrest_Type.html')
