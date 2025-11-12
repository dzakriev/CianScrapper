import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
from typing import Dict, Any

CLEAN_PATH = "cian_clean.csv"
OUTPUT_DIR = "visualisations"


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    return df


def describe_dataset(df: pd.DataFrame) -> Dict[str, Any]:
    info = {
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": list(df.columns),
        "dtypes": df.dtypes.to_dict(),
        "missing_values": df.isnull().sum().to_dict(),
        "duplicates": df.duplicated().sum(),
    }
    return info


def print_dataset_info(info: Dict[str, Any]):
    print("=" * 60)
    print("ОПИСАНИЕ НАБОРА ДАННЫХ")
    print("=" * 60)
    print(f"Количество строк: {info['rows']}")
    print(f"Количество столбцов: {info['columns']}")
    print(f"\nСтолбцы: {', '.join(info['column_names'])}")
    print("\nТипы данных:")
    for col, dtype in info['dtypes'].items():
        print(f"  {col}: {dtype}")
    print("\nПропущенные значения:")
    for col, count in info['missing_values'].items():
        if count > 0:
            print(f"  {col}: {count}")
    if all(v == 0 for v in info['missing_values'].values()):
        print("  Пропущенных значений нет")
    print(f"\nДубликаты: {info['duplicates']}")
    print("=" * 60)


def eda_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    results = {}
    
    if 'district' in df.columns and 'price' in df.columns:
        price_by_district = df.groupby('district')['price'].agg(['mean', 'median', 'count'])
        results['price_by_district'] = price_by_district
    
    if 'total_area' in df.columns and 'price' in df.columns:
        df_clean = df.dropna(subset=['price', 'total_area'])
        if len(df_clean) > 0:
            correlation_price_area = df_clean['price'].corr(df_clean['total_area'])
            results['correlation_price_area'] = correlation_price_area
    
    if 'rooms' in df.columns and 'price' in df.columns:
        df_clean = df.dropna(subset=['price', 'rooms'])
        if len(df_clean) > 0:
            price_by_rooms = df_clean.groupby('rooms')['price'].mean()
            results['price_by_rooms'] = price_by_rooms
    
    if 'district' in df.columns and 'price' in df.columns and 'total_area' in df.columns:
        df_clean = df.dropna(subset=['district', 'price', 'total_area'])
        if len(df_clean) > 0:
            df_clean['price_per_sqm'] = df_clean['price'] / df_clean['total_area']
            price_per_sqm_by_district = df_clean.groupby('district')['price_per_sqm'].mean()
            results['price_per_sqm_by_district'] = price_per_sqm_by_district
    
    if 'district' in df.columns and 'floors_total' in df.columns:
        df_clean = df.dropna(subset=['district', 'floors_total'])
        if len(df_clean) > 0:
            avg_floors_by_district = df_clean.groupby('district')['floors_total'].mean()
            results['avg_floors_by_district'] = avg_floors_by_district
    
    return results


def print_eda_results(results: Dict[str, Any], df: pd.DataFrame):
    print("\n" + "=" * 60)
    print("ИССЛЕДОВАТЕЛЬСКИЙ АНАЛИЗ ДАННЫХ (EDA)")
    print("=" * 60)
    
    if 'price_by_district' in results:
        print("\nРаспределение цен по районам:")
        print(results['price_by_district'])
    
    if 'correlation_price_area' in results:
        print(f"\nКорреляция между ценой и площадью: {results['correlation_price_area']:.4f}")
    
    if 'price_by_rooms' in results:
        print("\nСредняя цена по количеству комнат:")
        print(results['price_by_rooms'])
    
    if 'price_per_sqm_by_district' in results:
        print("\nСредняя цена за квадратный метр по районам:")
        print(results['price_per_sqm_by_district'])
    
    if 'avg_floors_by_district' in results:
        print("\nСредняя этажность зданий по районам:")
        print(results['avg_floors_by_district'])
    
    print("=" * 60)


def create_visualizations(
    df: pd.DataFrame,
    *,
    show: bool = True,
    output_dir: str = OUTPUT_DIR,
):
    try:
        plt.style.use('seaborn-v0_8')
    except OSError:
        try:
            plt.style.use('seaborn')
        except OSError:
            plt.style.use('default')
    sns.set_palette("husl")
    
    if 'price' in df.columns:
        df_price = df.dropna(subset=['price'])
        if len(df_price) > 0:
            plt.figure(figsize=(10, 6))
            plt.hist(df_price['price'], bins=30, edgecolor='black', alpha=0.7)
            plt.xlabel('Цена (руб.)')
            plt.ylabel('Частота')
            plt.title('Гистограмма распределения цен')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            if show:
                plt.show()
            else:
                plt.close()
    
    if 'price' in df.columns and 'total_area' in df.columns:
        df_clean = df.dropna(subset=['price', 'total_area'])
        if len(df_clean) > 0:
            plt.figure(figsize=(10, 6))
            plt.scatter(df_clean['total_area'], df_clean['price'], alpha=0.6, s=50)
            plt.xlabel('Площадь (м²)')
            plt.ylabel('Цена (руб.)')
            plt.title('Зависимость цены от площади')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            if show:
                plt.show()
            else:
                plt.close()
    
    if 'district' in df.columns and 'price' in df.columns:
        df_clean = df.dropna(subset=['district', 'price'])
        if len(df_clean) > 0:
            price_by_district = df_clean.groupby('district')['price'].mean().sort_values(ascending=False)
            plt.figure(figsize=(12, 6))
            price_by_district.plot(kind='bar', color='steelblue', edgecolor='black')
            plt.xlabel('Район')
            plt.ylabel('Средняя цена (руб.)')
            plt.title('Средняя цена по районам')
            plt.xticks(rotation=45, ha='right')
            plt.grid(True, alpha=0.3, axis='y')
            plt.tight_layout()
            if show:
                plt.show()
            else:
                plt.close()


def analyze():
    print("Загрузка данных...")
    df = load_data(CLEAN_PATH)
    
    print("Анализ набора данных...")
    info = describe_dataset(df)
    print_dataset_info(info)
    
    print("\nПроведение EDA...")
    results = eda_analysis(df)
    print_eda_results(results, df)
    
    print("\nСоздание визуализаций...")
    create_visualizations(df)
    
    print("\n" + "=" * 60)
    print("АНАЛИЗ ЗАВЕРШЕН")
    print("=" * 60)


if __name__ == "__main__":
    analyze()

