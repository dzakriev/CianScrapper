import pandas as pd
from typing import Dict, Optional

CLEAN_PATH = "cian_clean.csv"
FEATURES_PATH = "cian_features.csv"

CURRENT_YEAR = 2025

CENTER_DISTRICTS = {
    "ЦАО": 0,
    "Тверской": 1,
    "Тверской м": 1,
    "Пресненский": 2,
    "Хамовники": 2,
    "Арбат": 1,
    "Замоскворечье": 2,
}

DISTRICT_DISTANCES = {
    "ЦАО": 0,
    "Тверской": 1,
    "Тверской м": 1,
    "Пресненский": 2,
    "Хамовники": 2,
    "Арбат": 1,
    "Замоскворечье": 2,
    "САО": 5,
    "Беговой": 5,
    "Беговой м": 5,
    "СВАО": 8,
    "ВАО": 7,
    "ЮВАО": 9,
    "ЮАО": 10,
    "ЮЗАО": 8,
    "ЗАО": 7,
    "СЗАО": 9,
    "НАО": 15,
    "ТАО": 20,
}


def calculate_price_per_m2(df: pd.DataFrame) -> pd.Series:
    if 'price' in df.columns and 'total_area' in df.columns:
        price_per_m2 = df['price'] / df['total_area']
        price_per_m2 = price_per_m2.replace([float('inf'), -float('inf')], None)
        return price_per_m2
    return pd.Series([None] * len(df))


def calculate_is_new_building(df: pd.DataFrame) -> pd.Series:
    if 'year_built' in df.columns:
        is_new = (df['year_built'] > 2010).astype(int)
        is_new = is_new.where(df['year_built'].notna(), None)
        return is_new
    return pd.Series([None] * len(df))


def calculate_age(df: pd.DataFrame) -> pd.Series:
    if 'year_built' in df.columns:
        age = CURRENT_YEAR - df['year_built']
        age = age.where(df['year_built'].notna(), None)
        age = age.where(age >= 0, None)
        return age
    return pd.Series([None] * len(df))


def calculate_floor_ratio(df: pd.DataFrame) -> pd.Series:
    if 'floor' in df.columns and 'floors_total' in df.columns:
        floor_ratio = df['floor'] / df['floors_total']
        floor_ratio = floor_ratio.replace([float('inf'), -float('inf')], None)
        floor_ratio = floor_ratio.where(
            (df['floor'].notna()) & (df['floors_total'].notna()) & 
            (df['floors_total'] > 0) & (df['floor'] > 0) &
            (df['floor'] <= df['floors_total']),
            None
        )
        return floor_ratio
    return pd.Series([None] * len(df))


def calculate_center_distance(df: pd.DataFrame) -> pd.Series:
    if 'district' not in df.columns:
        return pd.Series([None] * len(df))
    
    distances = []
    for district in df['district']:
        if pd.isna(district):
            distances.append(None)
            continue
        
        district_str = str(district).strip()
        distance = None
        
        for key, value in DISTRICT_DISTANCES.items():
            if key.lower() in district_str.lower():
                distance = value
                break
        
        if distance is None:
            if any(okrug in district_str for okrug in ["ЦАО", "САО", "СВАО", "ВАО", "ЮВАО", "ЮАО", "ЮЗАО", "ЗАО", "СЗАО"]):
                for okrug in ["ЦАО", "САО", "СВАО", "ВАО", "ЮВАО", "ЮАО", "ЮЗАО", "ЗАО", "СЗАО"]:
                    if okrug in district_str:
                        distance = DISTRICT_DISTANCES.get(okrug, 10)
                        break
        
        distances.append(distance)
    
    return pd.Series(distances)


def create_features(df: pd.DataFrame) -> pd.DataFrame:
    df_features = df.copy()
    
    print("Создание признака: price_per_m2 (цена за квадратный метр)...")
    df_features['price_per_m2'] = calculate_price_per_m2(df_features)
    
    print("Создание признака: is_new_building (новостройка после 2010 года)...")
    df_features['is_new_building'] = calculate_is_new_building(df_features)
    
    print("Создание признака: age (возраст здания)...")
    df_features['age'] = calculate_age(df_features)
    
    print("Создание признака: floor_ratio (отношение этажа к общему количеству этажей)...")
    df_features['floor_ratio'] = calculate_floor_ratio(df_features)
    
    print("Создание признака: center_distance (расстояние до центра)...")
    df_features['center_distance'] = calculate_center_distance(df_features)
    
    return df_features


def save_features(df: pd.DataFrame, path: str):
    df.to_csv(path, index=False, encoding='utf-8-sig')
    print(f"\nДанные с признаками сохранены в {path}")
    print(f"Количество строк: {len(df)}")
    print(f"Количество столбцов: {len(df.columns)}")
    print(f"\nНовые признаки:")
    new_features = ['price_per_m2', 'is_new_building', 'age', 'floor_ratio', 'center_distance']
    for feature in new_features:
        if feature in df.columns:
            non_null = df[feature].notna().sum()
            print(f"  - {feature}: {non_null} непустых значений")


def engineer_features():
    print("=" * 60)
    print("ГЕНЕРАЦИЯ ПРИЗНАКОВ (FEATURE ENGINEERING)")
    print("=" * 60)
    
    print(f"\nЗагрузка данных из {CLEAN_PATH}...")
    df = pd.read_csv(CLEAN_PATH)
    print(f"Загружено {len(df)} строк, {len(df.columns)} столбцов")
    
    print("\nСоздание дополнительных признаков...")
    df_features = create_features(df)
    
    print(f"\nСохранение данных в {FEATURES_PATH}...")
    save_features(df_features, FEATURES_PATH)
    
    print("\n" + "=" * 60)
    print("ГЕНЕРАЦИЯ ПРИЗНАКОВ ЗАВЕРШЕНА")
    print("=" * 60)


if __name__ == "__main__":
    engineer_features()

