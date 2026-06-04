import os
import subprocess
import glob
from pathlib import Path
import sys

def parse_seed_files(base_dir):
    """
    遍历目录结构并解析SEED文件
    
    目录结构：
    base_dir/
    ├── 2017/
    │   ├── 201701/
    │   │   └── *.SEED
    │   └── 201702/
    │       └── *.SEED
    └── 2018/
        └── ...
    """
    
    # 检查rdseed是否可用
    try:
        subprocess.run(['rdseed', '-h'], 
                      capture_output=True, 
                      check=False)
    except FileNotFoundError:
        print("错误: 未找到rdseed命令，请确保已安装rdseed并已添加到PATH")
        print("可以从IRIS下载: https://ds.iris.edu/pub/programs/rdseed/")
        return False
    
    processed_count = 0
    error_count = 0
    
    # 遍历根目录下的所有子目录（年份）
    for year_dir in Path(base_dir).iterdir():
        if not year_dir.is_dir():
            continue
            
        print(f"\n处理年份目录: {year_dir.name}")
        
        # 遍历年份目录下的所有月份子目录
        for month_dir in year_dir.iterdir():
            if not month_dir.is_dir():
                continue
                
            print(f"  处理月份目录: {month_dir.name}")
            
            # 查找当前目录中的所有.SEED文件
            seed_files = list(month_dir.glob("*.SEED")) + list(month_dir.glob("*.seed"))
            
            if not seed_files:
                print(f"    未找到SEED文件")
                continue
                
            # 切换到当前目录，确保输出文件在正确的位置
            original_cwd = os.getcwd()
            os.chdir(month_dir)
            
            # 处理每个SEED文件
            for seed_file in seed_files:
                print(f"    正在解析: {seed_file.name}")
                
                # 构建命令
                cmd = ['rdseed', '-pdf', str(seed_file.name)]
                
                try:
                    # 执行rdseed命令
                    result = subprocess.run(
                        cmd,
                        capture_output=True,
                        text=True,
                        timeout=300  # 5分钟超时
                    )
                    
                    if result.returncode == 0:
                        print(f"      成功解析 {seed_file.name}")
                        processed_count += 1
                        
                        # 检查生成了哪些文件
                        generated_files = list(month_dir.glob(f"{seed_file.stem}*"))
                        for f in generated_files:
                            if f.suffix.lower() not in ['.seed', '.seed.orig']:
                                print(f"      生成文件: {f.name}")
                    
                    else:
                        print(f"      解析失败: {seed_file.name}")
                        print(f"      错误信息: {result.stderr[:200]}...")
                        error_count += 1
                        
                except subprocess.TimeoutExpired:
                    print(f"      超时: {seed_file.name} 解析时间过长")
                    error_count += 1
                except Exception as e:
                    print(f"      异常: {seed_file.name} - {str(e)}")
                    error_count += 1
            
            # 切换回原始工作目录
            os.chdir(original_cwd)
    
    print(f"\n处理完成!")
    print(f"成功解析: {processed_count} 个文件")
    print(f"解析失败: {error_count} 个文件")
    
    return processed_count > 0


def batch_parse_seed_files(base_dir, pattern="*.SEED"):
    """
    批量处理SEED文件的简化版本
    """
    
    all_seed_files = []
    
    # 递归查找所有SEED文件
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.upper().endswith('.SEED'):
                seed_path = os.path.join(root, file)
                all_seed_files.append(seed_path)
    
    if not all_seed_files:
        print(f"在目录 {base_dir} 中未找到SEED文件")
        return False
    
    print(f"找到 {len(all_seed_files)} 个SEED文件")
    
    processed_count = 0
    error_count = 0
    
    for i, seed_path in enumerate(all_seed_files, 1):
        print(f"\n[{i}/{len(all_seed_files)}] 处理: {seed_path}")
        
        # 切换到文件所在目录
        file_dir = os.path.dirname(seed_path)
        file_name = os.path.basename(seed_path)
        original_cwd = os.getcwd()
        os.chdir(file_dir)
        
        # 执行rdseed命令
        cmd = ['rdseed', '-pdf', file_name]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300
            )
            
            if result.returncode == 0:
                print(f"  成功")
                processed_count += 1
            else:
                print(f"  失败: {result.stderr[:200]}")
                error_count += 1
                
        except Exception as e:
            print(f"  异常: {str(e)}")
            error_count += 1
        
        os.chdir(original_cwd)
    
    print(f"\n处理完成!")
    print(f"成功: {processed_count}, 失败: {error_count}")
    
    return processed_count > 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("使用方法: python parse_seed.py <数据目录>")
        print("示例: python parse_seed.py ./data")
        print("或者: python parse_seed.py ./data batch (批量模式)")
        sys.exit(1)
    
    data_dir = sys.argv[1]
    
    if not os.path.exists(data_dir):
        print(f"错误: 目录 {data_dir} 不存在")
        sys.exit(1)
    
    # 选择处理模式
    if len(sys.argv) > 2 and sys.argv[2] == "batch":
        print(f"使用批量模式处理目录: {data_dir}")
        success = batch_parse_seed_files(data_dir)
    else:
        print(f"使用目录结构模式处理: {data_dir}")
        success = parse_seed_files(data_dir)
    
    if success:
        print("\nSEED文件解析完成!")
    else:
        print("\nSEED文件解析过程中出现问题")
