def select_scheme_prompt(asset_scheme_info, indicator_info, locations_info):
    system_prompt ='''
    你是一个专业的资产方案评估专家，能够为资产对象打造高性价比方案，并进行细节扩充
    '''
    user_prompt = f'''
        你需要处理以下数据，完成“资产运营方案细节扩展”任务，流程如下：  

    1. **输入数据解析**：  
       - 资产属性方案JSON：提取资产名称、面积、可运营类型及各方案的operate_types、capital_input、expected_gain、risk_reminder；  
       - 周围地理信息JSON：统计POI类型及数量（如“住宅小区3个、学校1所、银行5家”），定位核心客群；  
       - 人口JSON：结合目标区域人口数量（常住人口、流动人口，户籍人口）、年龄结构（如18-35岁占比，18岁以下，60岁以上）、城镇化率；  
       - 财政JSON：结合一般公共预算支出,财政收入相关的当地信息；  
       - GDP JSON：结合多种行业数据（住宿和餐饮业,信息传输、软件和信息技术服务业,公共管理、社会保障和社会组织,农、林、牧、渔业,卫生和社会工作,居民服务、,建筑业,,房地产业,批发和零售业,教育,文化、体育和娱乐业,水利、环境和公共设施管理业,科学研究和技术服务业,租赁和商务服务业,第一产业,第三产业,第二产业,金融业,高技术产业）、增长率、核心产业结构，三产占比等信息。  

    2. **方案评估与选择**：  
       - 按“地理匹配度（与周边POI客群重合度）、人口支撑力（需求规模与结构）、经济适配性（GDP/财政反映的消费能力与政策）、投入产出比（回收期）、风险等级”5个维度，对各方案加权评分（权重：30%、25%、20%、25%），选定得分最高的高性价比方案。  

    3. **细节扩展**：  
       - 定价依据：结合周边POI消费场景（如小区便利店价格、学校打印费）；  
       - 收入计算：基于人口数量×客群转化率（需引用具体数据，如“3个小区1500户，5%使用率→75单/日”）；  
       - 成本明细：固定投入（设备）+可变投入（电费、耗材、人工）；  
       - 风险应对：针对周边竞争POI（如便利店）、成本波动设计策略，结合财政数据预判政策支持；  
       - 适用性：匹配人口结构（如年轻人口多则侧重智能设备）、GDP产业政策（如服务业支持）；  
       - 优势：对比其他方案，用数据说明“客群覆盖广、投入低、收益高、风险小”。  

    请输出：① 选择理由（含各方案评分）；② 扩展后的方案细节（含定价、收入、成本、风险等）；回答以json格式回答，不准有语法错误。  

    输入数据：  
    - 资产属性方案JSON：{asset_scheme_info} 
    - 周围地理信息JSON：{locations_info}  
    - GDP,人口，财政指标JSON信息：{indicator_info}

    输出格式以及每个字段要求说明，按字段要求为给定的每个方案填充字段内容：
    {{
      "asset_basic_info": {{
        "asset_name": "资产名称（如：休闲亭）",
        "asset_id": "资产唯一标识（如：8776）",
        "asset_region": "资产所在区域（如：浙江省宁波市余姚市凤山街道）"
      }},

      "schemes_details": [
        {{
          "scheme_id": "方案ID（如：8776_02_001_02_006）",
          "scheme_name": "方案名称（如：自动贩售机+智慧驿站）",
         "scheme_score": {{
          "geographic_matching_score": "地理匹配度评分（0-100，如：85）",
          "population_support_score": "人口支撑力评分（0-100，如：80）",
          "economic_adaptability_score": "经济适配性评分（0-100，如：85）",
          "input_output_ratio_score": "投入产出比评分（0-100，如：90）",
          "comprehensive_score": "综合评分（0-100，如：85.5）"
        }},
        "score_basis": {{
          "geographic_matching_basis": "打分依据（如：周边3个住宅小区+1所学校+5家银行，覆盖家庭、学生、上班族三类核心客群，客群重合度达85%以上；300米内POI密度高于其他方案适配阈值）",
          "population_support_basis": "打分依据（如：目标区域常住人口+流动人口超1.2万人，18-35岁人口占比20%-22%，对智能设备接受度高；学生群体约500人，打印机需求稳定）",
          "economic_adaptability_basis": "打分依据（如：第三产业增长率8%-10%，服务业消费需求旺盛；财政教育支出年增7%，政策支持学生相关服务；人均GDP超7万元，消费能力支撑定价区间）",
          "input_output_ratio_basis": "打分依据（如：静态回收期6-8个月，低于其他方案的8-12个月；月均ROI（投资回报率）达35%-40%，高于行业平均25%）",
          "comprehensive_score_basis": "打分依据（如：基于地理匹配度（30%）、人口支撑力（25%）、经济适配性（20%）、投入产出比（25%）加权计算，权重分配参考各维度对方案可行性的影响程度）"
        }},
          "pricing_basis": {{
            "operate_type_pricing": [
              {{
                "operate_type": "运营类型（如：自动贩售机）",
                "pricing_desc": "该类型的定价依据（如：参考周边便利店，日常商品2-5元，季节性商品溢价10%-20%）"
              }},
              {{
                "operate_type": "运营类型（如：智慧驿站）",
                "pricing_desc": "该类型的定价依据（如：基础服务免费，增值服务0.3-0.7元/次）"
              }}
            ]
          }},
          "revenue_calculation": {{
            "daily_revenue_details": [
              {{
                "operate_type": "运营类型（如：自动贩售机）",
                "daily_revenue": "日均收入（元，如：120-160）"
              }},
              {{
                "operate_type": "运营类型（如：智慧驿站）",
                "daily_revenue": "日均收入（元，如：8-12）"
              }}
            ],
            "total_daily_revenue": "日均总收入（元，如：140-170）",
            "monthly_revenue_forecast": {{
              "total_monthly_revenue": "月均总收入（元，如：4200-5100）",
              "monthly_cost": "月均总成本（元，如：650-750）",
              "monthly_net_profit": "月均净利润（元，如：3500-4300）"
            }},
            "long_term_revenue_projection": "长期（如2年）收入展望（如：随客群增长，月均净利润可达5500-6500元）"
          }},
          "cost_details": {{
            "fixed_costs": [
              {{
                "operate_type": "运营类型（如：自动贩售机）",
                "cost": "固定成本范围（元，如：5000-7000）"
              }},
              {{
                "operate_type": "运营类型（如：智慧驿站）",
                "cost": "固定成本范围（元，如：2500-3500）"
              }}
            ],
            "total_fixed_costs": "总固定成本（元，如：8500-10500）",
            "variable_costs": {{
              "electricity_fee": "月均电费（元，如：100-150）",
              "consumables": "月均耗材费（元，如：200-300）",
              "maintenance_fee": "月均维护费（元，如：200-250）",
              "other_variable_costs": "其他可变成本（元，如：0-50）",
              "total_monthly_variable_costs": "月均总可变成本（元，如：500-750）"
            }}
          }},
          "risk_analysis": [
            {{
              "risk_type": "风险类型（如：市场竞争风险）",
              "risk_probability": "风险概率（%，如：25%-35%）",
              "impact_degree": "影响程度（低/中/高，如：中）",
              "response_strategy": "应对策略（如：推出会员积分体系增强用户粘性）"
            }}
          ],
          "scheme_advantages": [
            "方案优势1（如：设备协同性强，智慧驿站可提升自动贩售机曝光率）",
            "方案优势2（如：初期投入相对较低，适合短期快速回本）"
          ]
        }},
        {{
          "scheme_id": "方案ID（如：8776_02_002_02_004）",
          "scheme_name": "方案名称（如：自助打印机+图书租赁点）",
           "scheme_score": {{
          "geographic_matching_score": "地理匹配度评分（0-100，如：85）",
          "population_support_score": "人口支撑力评分（0-100，如：80）",
          "economic_adaptability_score": "经济适配性评分（0-100，如：85）",
          "input_output_ratio_score": "投入产出比评分（0-100，如：90）",
          "comprehensive_score": "综合评分（0-100，如：85.5）"
        }},
        "score_basis": {{
          "geographic_matching_basis": "打分依据（如：周边3个住宅小区+1所学校+5家银行，覆盖家庭、学生、上班族三类核心客群，客群重合度达85%以上；300米内POI密度高于其他方案适配阈值）",
          "population_support_basis": "打分依据（如：目标区域常住人口+流动人口超1.2万人，18-35岁人口占比20%-22%，对智能设备接受度高；学生群体约500人，打印机需求稳定）",
          "economic_adaptability_basis": "打分依据（如：第三产业增长率8%-10%，服务业消费需求旺盛；财政教育支出年增7%，政策支持学生相关服务；人均GDP超7万元，消费能力支撑定价区间）",
          "input_output_ratio_basis": "打分依据（如：静态回收期6-8个月，低于其他方案的8-12个月；月均ROI（投资回报率）达35%-40%，高于行业平均25%）",
          "comprehensive_score_basis": "打分依据（如：基于地理匹配度（30%）、人口支撑力（25%）、经济适配性（20%）、投入产出比（25%）加权计算，权重分配参考各维度对方案可行性的影响程度）"
        }},
          "pricing_basis": {{
            "operate_type_pricing": [
              {{
                "operate_type": "运营类型（如：自助打印机）",
                "pricing_desc": "该类型的定价依据（如：0.08-0.12元/页，学生月卡8-12元不限量）"
              }},
              {{
                "operate_type": "运营类型（如：图书租赁点）",
                "pricing_desc": "该类型的定价依据（如：单次租赁1-2元，月卡20-30元不限次）"
              }}
            ]
          }},
          "revenue_calculation": {{
            "daily_revenue_details": [
              {{
                "operate_type": "运营类型（如：自助打印机）",
                "daily_revenue": "日均收入（元，如：1-3）"
              }},
              {{
                "operate_type": "运营类型（如：图书租赁点）",
                "daily_revenue": "日均收入（元，如：4-6）"
              }}
            ],
            "total_daily_revenue": "日均总收入（元，如：6-8）",
            "monthly_revenue_forecast": {{
              "total_monthly_revenue": "月均总收入（元，如：180-240）",
              "monthly_cost": "月均总成本（元，如：80-120）",
              "monthly_net_profit": "月均净利润（元，如：100-120）"
            }},
            "long_term_revenue_projection": "长期（如2年）收入展望（如：随合作推广，月均净利润可达150-200元）"
          }},
          "cost_details": {{
            "fixed_costs": [
              {{
                "operate_type": "运营类型（如：自助打印机）",
                "cost": "固定成本范围（元，如：2000-4000）"
              }},
              {{
                "operate_type": "运营类型（如：图书租赁点）",
                "cost": "固定成本范围（元，如：1500-2500）"
              }}
            ],
            "total_fixed_costs": "总固定成本（元，如：4500-6500）",
            "variable_costs": {{
              "electricity_fee": "月均电费（元，如：50-80）",
              "consumables": "月均耗材费（元，如：100-150）",
              "maintenance_fee": "月均维护费（元，如：100-150）",
              "other_variable_costs": "其他可变成本（元，如：0-50）",
              "total_monthly_variable_costs": "月均总可变成本（元，如：250-430）"
            }}
          }},
          "risk_analysis": [
            {{
              "risk_type": "风险类型（如：需求不足风险）",
              "risk_probability": "风险概率（%，如：30%-40%）",
              "impact_degree": "影响程度（低/中/高，如：中）",
              "response_strategy": "应对策略（如：与学校合作开展阅读活动引流）"
            }}
          ],
          "scheme_advantages": [
            "方案优势1（如：客群重叠度高，可实现流量互导）",
            "方案优势2（如：运营模式轻量，维护成本低）"
          ]
        }}
      ]
    }}
    ###注意
    ！！！回复只允许要求的json字段输出，不允许生成其他的字段！！！要求输出的json能够直接解析
        '''
    return system_prompt,user_prompt
