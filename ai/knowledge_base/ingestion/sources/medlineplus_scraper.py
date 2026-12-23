"""
Sample medical knowledge from trusted sources
For production: implement actual scrapers for MedlinePlus, NIH, WHO, etc.
This provides sample data structure
"""
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


def get_sample_medical_knowledge() -> List[Dict]:
    """
    Get sample medical knowledge documents
    In production, this would scrape from MedlinePlus, NIH, WHO, etc.
    
    Returns:
        List of document dictionaries
    """
    
    # Sample medical knowledge from trusted sources
    # In production, implement actual web scraping with proper attribution
    
    sample_docs = [
        {
            "title": "Diabetes Overview",
            "content": """Diabetes is a disease that occurs when your blood glucose, also called blood sugar, is too high. 
            Blood glucose is your main source of energy and comes from the food you eat. Insulin, a hormone made by the pancreas, 
            helps glucose from food get into your cells to be used for energy. Sometimes your body doesn't make enough—or any—insulin 
            or doesn't use insulin well. Glucose then stays in your blood and doesn't reach your cells. Over time, having too much 
            glucose in your blood can cause health problems. Type 1 diabetes occurs when your immune system attacks and destroys the 
            cells in your pancreas that make insulin. Type 2 diabetes, the most common type, can develop at any age and occurs when 
            your body doesn't make or use insulin well. Gestational diabetes develops in some women during pregnancy.""",
            "source": "MedlinePlus",
            "source_url": "https://medlineplus.gov/diabetes.html",
            "category": "Chronic Disease",
            "keywords": ["diabetes", "blood sugar", "insulin", "pancreas", "type 1", "type 2"]
        },
        {
            "title": "Hypertension (High Blood Pressure)",
            "content": """Hypertension, or high blood pressure, is when the force of blood against your artery walls is consistently too high. 
            Normal blood pressure is less than 120/80 mm Hg. Blood pressure higher than 180/120 mm Hg is a hypertensive emergency or crisis. 
            High blood pressure usually has no symptoms, but it can cause serious problems such as stroke, heart failure, heart attack, and 
            kidney disease. You can help prevent high blood pressure by eating a healthy diet low in salt, exercising regularly, maintaining 
            a healthy weight, limiting alcohol, not smoking, and managing stress. If lifestyle changes don't help, your doctor may prescribe 
            medication to lower your blood pressure.""",
            "source": "MedlinePlus",
            "source_url": "https://medlineplus.gov/highbloodpressure.html",
            "category": "Cardiovascular",
            "keywords": ["hypertension", "blood pressure", "stroke", "heart", "cardiovascular"]
        },
        {
            "title": "Understanding Cholesterol",
            "content": """Cholesterol is a waxy, fat-like substance found in all cells of the body. Your body needs some cholesterol to make 
            hormones, vitamin D, and substances that help you digest foods. Your body makes all the cholesterol it needs. However, cholesterol 
            also is found in foods from animal sources. If you have too much cholesterol in your blood, it can combine with other substances 
            and form plaque. Plaque sticks to the walls of your arteries, leading to atherosclerosis. LDL cholesterol is considered bad 
            cholesterol because it contributes to fatty buildups in arteries. HDL cholesterol is considered good cholesterol because it helps 
            remove other forms of cholesterol from your bloodstream. High levels of triglycerides combined with high LDL or low HDL cholesterol 
            can increase your risk for heart attack and stroke.""",
            "source": "NIH",
            "source_url": "https://www.nhlbi.nih.gov/health/high-blood-cholesterol",
            "category": "Cardiovascular",
            "keywords": ["cholesterol", "LDL", "HDL", "triglycerides", "heart disease", "plaque"]
        },
        {
            "title": "Common Cold Information",
            "content": """The common cold is a viral infection of your nose and throat (upper respiratory tract). Many types of viruses can cause a 
            common cold. Most people recover from a common cold in a week or 10 days. Symptoms might last longer in people who smoke. If symptoms 
            don't improve, see your doctor. Symptoms include runny or stuffy nose, sore throat, cough, congestion, slight body aches, sneezing, 
            and low-grade fever. There's no cure for the common cold. Antibiotics are of no use against cold viruses. Treatment is directed at 
            relieving signs and symptoms. Rest, stay hydrated, soothe your throat, combat stuffiness, and relieve pain. Wash your hands often, 
            avoid close contact with people who are sick, and don't touch your face.""",
            "source": "MedlinePlus",
            "source_url": "https://medlineplus.gov/commoncold.html",
            "category": "Infectious Disease",
            "keywords": ["cold", "virus", "respiratory", "infection", "symptoms"]
        },
        {
            "title": "Healthy Eating Guidelines",
            "content": """Healthy eating means eating a variety of foods that give you the nutrients you need to maintain your health, feel good, 
            and have energy. These nutrients include protein, carbohydrates, fat, water, vitamins, and minerals. A healthy eating plan emphasizes 
            vegetables, fruits, whole grains, and fat-free or low-fat dairy products. It includes lean meats, poultry, fish, beans, eggs, and nuts. 
            It limits saturated and trans fats, sodium, and added sugars. Control your portion sizes and eat at regular times. Choose foods with 
            less sodium, saturated fats, and added sugars. Drink water instead of sugary drinks. The Dietary Guidelines for Americans recommend 
            a healthy eating pattern across the lifespan to promote health and prevent chronic diseases.""",
            "source": "NIH",
            "source_url": "https://www.niddk.nih.gov/health-information/weight-management/healthy-eating-physical-activity",
            "category": "Nutrition",
            "keywords": ["healthy eating", "nutrition", "diet", "food", "vitamins", "minerals"]
        },
        {
            "title": "Physical Activity Benefits",
            "content": """Regular physical activity is one of the most important things you can do for your health. Being physically active can improve 
            your brain health, help manage weight, reduce the risk of disease, strengthen bones and muscles, and improve your ability to do everyday 
            activities. Adults who sit less and do any amount of moderate-to-vigorous physical activity gain some health benefits. Some benefits of 
            physical activity happen right after a session of moderate-to-vigorous physical activity. Adults need at least 150 minutes of moderate-intensity 
            physical activity and should perform muscle-strengthening exercises on 2 or more days each week. Being active 5 or more hours per week can provide 
            even more benefits. Gradually increase the amount of physical activity you get over time.""",
            "source": "CDC",
            "source_url": "https://www.cdc.gov/physicalactivity/basics/pa-health/index.htm",
            "category": "Wellness",
            "keywords": ["exercise", "physical activity", "fitness", "health", "movement"]
        },
        {
            "title": "Mental Health Basics",
            "content": """Mental health includes our emotional, psychological, and social well-being. It affects how we think, feel, and act. It also helps 
            determine how we handle stress, relate to others, and make healthy choices. Mental health is important at every stage of life. Mental illnesses 
            are common in the United States. Many factors contribute to mental health problems, including biological factors such as genes, life experiences 
            such as trauma or abuse, and family history of mental health problems. Warning signs of mental illness include eating or sleeping too much or too little, 
            pulling away from people, having low or no energy, feeling numb, experiencing unexplained aches and pains, feeling helpless, engaging in substance abuse, 
            thinking of harming yourself or others. Get help if you're experiencing these symptoms.""",
            "source": "MentalHealth.gov",
            "source_url": "https://www.mentalhealth.gov/basics/what-is-mental-health",
            "category": "Mental Health",
            "keywords": ["mental health", "depression", "anxiety", "stress", "emotional", "psychological"]
        },
        {
            "title": "Sleep and Health",
            "content": """Sleep plays a vital role in good health and well-being throughout your life. Getting enough quality sleep can help protect your mental 
            health, physical health, quality of life, and safety. The way you feel while you're awake depends in part on what happens while you're sleeping. 
            During sleep, your body is working to support healthy brain function and maintain your physical health. Sleep helps your brain work properly. Sleep deficiency 
            can lead to trouble making decisions, solving problems, controlling emotions, and coping with change. Adults need 7-8 hours of sleep per night. Children 
            and teens need even more sleep. To improve sleep quality: go to bed and wake up at the same time, exercise daily, avoid caffeine and alcohol before bed, 
            keep your bedroom dark and quiet.""",
            "source": "NIH",
            "source_url": "https://www.nhlbi.nih.gov/health/sleep",
            "category": "Wellness",
            "keywords": ["sleep", "rest", "insomnia", "health", "sleep quality"]
        }
    ]
    
    logger.info(f"Loaded {len(sample_docs)} sample medical knowledge documents")
    return sample_docs


def get_emergency_knowledge() -> List[Dict]:
    """Get emergency medical knowledge"""
    
    emergency_docs = [
        {
            "title": "Heart Attack Warning Signs",
            "content": """Heart attack signs and symptoms include chest pain or discomfort, which may feel like pressure, squeezing, fullness, or pain 
            in the center or left side of the chest that lasts more than a few minutes or goes away and comes back. Other symptoms include pain or discomfort 
            in one or both arms, back, neck, jaw, or stomach. Shortness of breath with or without chest discomfort. Breaking out in a cold sweat, nausea, 
            or lightheadedness. Call emergency services (108 in India) immediately if you experience these symptoms. Don't wait to get help. Time is critical.""",
            "source": "American Heart Association",
            "source_url": "https://www.heart.org/en/health-topics/heart-attack/warning-signs-of-a-heart-attack",
            "category": "Emergency",
            "keywords": ["heart attack", "chest pain", "emergency", "cardiac", "symptoms"]
        },
        {
            "title": "Stroke Warning Signs - FAST",
            "content": """Stroke is a medical emergency. Know the warning signs of stroke and call emergency services immediately. Remember FAST: 
            Face drooping - Ask the person to smile. Does one side of the face droop? Arm weakness - Ask the person to raise both arms. Does one arm drift downward? 
            Speech difficulty - Ask the person to repeat a simple phrase. Is their speech slurred or strange? Time to call emergency services - If you observe any 
            of these signs, call 108 immediately. Other symptoms include sudden numbness or weakness in the leg, sudden confusion, sudden trouble seeing, sudden 
            trouble walking, sudden severe headache with no known cause.""",
            "source": "CDC",
            "source_url": "https://www.cdc.gov/stroke/signs_symptoms.htm",
            "category": "Emergency",
            "keywords": ["stroke", "FAST", "emergency", "brain", "symptoms", "paralysis"]
        }
    ]
    
    return emergency_docs
