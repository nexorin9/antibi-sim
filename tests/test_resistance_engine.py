"""
耐药率计算引擎单元测试
"""

import pytest
from antibi_sim.models import Drug, Strain, Department
from antibi_sim.engine import ResistanceCalculator


class TestResistanceCalculator:
    """ResistanceCalculator 单元测试"""

    @pytest.fixture
    def calculator(self):
        """创建计算器实例"""
        return ResistanceCalculator()

    @pytest.fixture
    def vancomycin(self):
        """创建万古霉素"""
        return Drug(
            id="vancomycin",
            name="万古霉素",
            category="glycopeptides",
            efficacy=0.9,
            resistance_pressure=0.05,
            cost=50.0,
            ddd=1.0,
            restricted_roles=["clinical_pharmacist"],
            contraindications=[]
        )

    @pytest.fixture
    def meropenem(self):
        """创建美罗培南"""
        return Drug(
            id="meropenem",
            name="美罗培南",
            category="carbapenems",
            efficacy=0.85,
            resistance_pressure=0.08,
            cost=80.0,
            ddd=1.0,
            restricted_roles=["clinical_pharmacist"],
            contraindications=[]
        )

    @pytest.fixture
    def mrsa_strain(self):
        """创建MRSA菌株"""
        return Strain(
            id="MRSA",
            name="MRSA",
            full_name="耐甲氧西林金黄色葡萄球菌",
            strain_type="MRSA",
            resistance_rate=0.3,
            sensitivity={"vancomycin": 0.9, "meropenem": 0.4}
        )

    @pytest.fixture
    def esbl_strain(self):
        """创建ESBL菌株"""
        return Strain(
            id="ESBL",
            name="ESBL",
            full_name="超广谱β-内酰胺酶菌",
            strain_type="ESBL",
            resistance_rate=0.2,
            sensitivity={"vancomycin": 0.3, "meropenem": 0.7}
        )

    @pytest.fixture
    def cre_strain(self):
        """创建CRE菌株"""
        return Strain(
            id="CRE",
            name="CRE",
            full_name="耐碳青霉烯类肠杆菌",
            strain_type="CRE",
            resistance_rate=0.1,
            sensitivity={"vancomycin": 0.2, "meropenem": 0.3}
        )

    @pytest.fixture
    def icu_department(self):
        """创建ICU科室（使用函数作用域避免状态污染）"""
        return Department(
            id="ICU",
            name="重症医学科",
            initial_resistance_matrix={"MRSA": 0.3, "ESBL": 0.2, "CRE": 0.1},
            patient_load=1.5,
            infection_pressure=1.2
        )

    @pytest.fixture
    def strain_sensitivity_map(self):
        """创建菌株敏感度映射"""
        return {
            "MRSA": {"vancomycin": 0.9, "meropenem": 0.4, "drug_a": 0.8, "drug_b": 0.3},
            "ESBL": {"vancomycin": 0.3, "meropenem": 0.7, "drug_a": 0.5, "drug_b": 0.5},
            "CRE": {"vancomycin": 0.2, "meropenem": 0.3, "drug_a": 0.3, "drug_b": 0.4}
        }

    # ===== calculate_pressure 测试 =====

    def test_calculate_pressure_high_sensitivity(self, calculator, vancomycin, mrsa_strain):
        """测试高敏感度时压力较低"""
        pressure = calculator.calculate_pressure(vancomycin, mrsa_strain)
        # MRSA对万古霉素敏感度高(0.9)，压力应为较小值
        assert isinstance(pressure, float)
        assert -0.1 <= pressure <= 0.15

    def test_calculate_pressure_low_sensitivity(self, calculator, vancomycin, cre_strain):
        """测试低敏感度时压力特征"""
        pressure = calculator.calculate_pressure(vancomycin, cre_strain)
        # CRE对万古霉素敏感度低(0.2)
        # 压力 = 0.05 * (1 - 0.2) - (0.9 * 0.2 * 0.5) = 0.04 - 0.09 = -0.05
        assert isinstance(pressure, float)
        assert -0.1 <= pressure <= 0.15

    def test_calculate_pressure_boundary(self, calculator, meropenem, mrsa_strain):
        """测试边界情况"""
        pressure = calculator.calculate_pressure(meropenem, mrsa_strain)
        # 压力应在合理范围内
        assert -0.1 <= pressure <= 0.15

    def test_calculate_pressure_from_sensitivity(self, calculator, vancomycin):
        """测试直接根据敏感度计算压力"""
        # 高敏感度
        pressure_high = calculator.calculate_pressure_from_sensitivity(vancomycin, 0.9)
        assert -0.1 <= pressure_high <= 0.15

        # 低敏感度
        pressure_low = calculator.calculate_pressure_from_sensitivity(vancomycin, 0.1)
        assert -0.1 <= pressure_low <= 0.15

    # ===== calculate_resistance_change 测试 =====

    def test_calculate_resistance_change_single_drug(
        self, calculator, icu_department, vancomycin, strain_sensitivity_map
    ):
        """测试单一药物使用后的耐药率变化"""
        drug_usage = [(vancomycin, 1.0)]
        changes = calculator.calculate_resistance_change(
            icu_department, drug_usage, strain_sensitivity_map
        )

        assert "MRSA" in changes
        assert "ESBL" in changes
        assert "CRE" in changes
        # 验证所有变化值在合理范围内
        for strain_id, change in changes.items():
            assert -0.15 <= change <= 0.15

    def test_calculate_resistance_change_multiple_drugs(
        self, calculator, icu_department, vancomycin, meropenem, strain_sensitivity_map
    ):
        """测试多种药物使用后的耐药率变化"""
        drug_usage = [(vancomycin, 1.0), (meropenem, 1.0)]
        changes = calculator.calculate_resistance_change(
            icu_department, drug_usage, strain_sensitivity_map
        )

        assert len(changes) == 3  # 3个菌株
        # 多种药物的压力应该累加

    def test_calculate_resistance_change_no_sensitivity_map(
        self, calculator, icu_department, vancomycin
    ):
        """测试不提供敏感度映射时使用默认值"""
        drug_usage = [(vancomycin, 1.0)]
        # 不传入strain_sensitivity_map，使用默认值0.5
        changes = calculator.calculate_resistance_change(icu_department, drug_usage)

        assert len(changes) == 3
        # 默认敏感度0.5时也有合理结果

    def test_apply_resistance_change(self, calculator, icu_department):
        """测试应用耐药率变化"""
        initial_mrsa = icu_department.get_resistance_rate("MRSA")
        initial_esbl = icu_department.get_resistance_rate("ESBL")
        initial_cre = icu_department.get_resistance_rate("CRE")
        changes = {"MRSA": 0.05, "ESBL": -0.03, "CRE": 0.02}

        calculator.apply_resistance_change(icu_department, changes)

        assert icu_department.get_resistance_rate("MRSA") == pytest.approx(initial_mrsa + 0.05, abs=0.001)
        assert icu_department.get_resistance_rate("ESBL") == pytest.approx(initial_esbl - 0.03, abs=0.001)
        assert icu_department.get_resistance_rate("CRE") == pytest.approx(initial_cre + 0.02, abs=0.001)

    def test_apply_resistance_change_boundary(self, calculator, icu_department):
        """测试边界情况：耐药率不能超过[0,1]"""
        changes = {"MRSA": 2.0, "ESBL": -2.0}  # 过大的变化

        calculator.apply_resistance_change(icu_department, changes)

        # 应该被限制在 [0, 1] 范围内
        assert 0.0 <= icu_department.get_resistance_rate("MRSA") <= 1.0
        assert 0.0 <= icu_department.get_resistance_rate("ESBL") <= 1.0

    # ===== cross_resistance_check 测试 =====

    def test_cross_resistance_known_pair(self, calculator, mrsa_strain):
        """测试已知的交叉耐药关系"""
        # MRSA和MRSE有交叉耐药关系
        mrse_strain = Strain(
            id="MRSE",
            name="MRSE",
            full_name="耐甲氧西林表皮葡萄球菌",
            strain_type="MRSE",
            resistance_rate=0.25
        )
        factor = calculator.cross_resistance_check(mrsa_strain, mrse_strain)
        assert factor == 0.8

    def test_cross_resistance_unknown_pair(self, calculator, mrsa_strain, esbl_strain):
        """测试未知的交叉耐药关系（应返回0）"""
        factor = calculator.cross_resistance_check(mrsa_strain, esbl_strain)
        assert factor == 0.0

    def test_cross_resistance_same_strain(self, calculator, mrsa_strain):
        """测试同种菌株（应返回0）"""
        factor = calculator.cross_resistance_check(mrsa_strain, mrsa_strain)
        assert factor == 0.0

    def test_calculate_cross_resistance_impact(self, calculator, mrsa_strain, esbl_strain):
        """测试交叉耐药影响计算"""
        change_rate = 0.1  # MRSA耐药率增加10%
        impact = calculator.calculate_cross_resistance_impact(mrsa_strain, esbl_strain, change_rate)
        # 影响应该较小（因为MRSA和ESBL无已知交叉耐药）
        assert abs(impact) < change_rate

    # ===== MRA_analysis 测试 =====

    def test_MRA_analysis_normal_department(self, calculator, icu_department):
        """测试正常科室的多重耐药分析"""
        results = calculator.MRA_analysis(icu_department)

        assert "is_high_risk" in results
        assert "mra_strains" in results
        assert "overall_resistance_level" in results
        assert "recommendations" in results
        assert isinstance(results["is_high_risk"], bool)

    def test_MRA_analysis_high_resistance_department(self, calculator):
        """测试高耐药科室的分析"""
        dept = Department(
            id="ICU",
            name="重症医学科",
            initial_resistance_matrix={"MRSA": 0.7, "ESBL": 0.6, "CRE": 0.5},
            patient_load=1.5,
            infection_pressure=1.2
        )

        results = calculator.MRA_analysis(dept)

        assert results["overall_resistance_level"] > 0.3
        # 高耐药情况下应有更多建议
        assert len(results["recommendations"]) > 0

    # ===== calculate_outbreak_risk 测试 =====

    def test_calculate_outbreak_risk(self, calculator, icu_department):
        """测试爆发风险计算"""
        risk = calculator.calculate_outbreak_risk(icu_department)

        assert 0.0 <= risk <= 1.0
        # ICU患者负荷较高，感染压力也较高，风险应该不低
        assert risk > 0

    def test_calculate_outbreak_risk_high_load(self, calculator):
        """测试高患者负荷时的爆发风险"""
        dept_high = Department(
            id="ICU",
            name="重症医学科",
            initial_resistance_matrix={"MRSA": 0.3},
            patient_load=3.0,
            infection_pressure=2.0
        )
        dept_normal = Department(
            id="WARD",
            name="普通病房",
            initial_resistance_matrix={"MRSA": 0.3},
            patient_load=1.0,
            infection_pressure=1.0
        )

        risk_high = calculator.calculate_outbreak_risk(dept_high)
        risk_normal = calculator.calculate_outbreak_risk(dept_normal)

        # 高负荷高压力下风险应该更高
        assert risk_high > risk_normal

    # ===== reset 测试 =====

    def test_reset(self, calculator):
        """测试计算器重置"""
        # 手动添加一些缓存数据
        calculator._pressure_cache["test"] = 1.0

        calculator.reset()

        assert len(calculator._pressure_cache) == 0


class TestResistanceCalculatorIntegration:
    """ResistanceCalculator 集成测试"""

    def test_full_drug_usage_simulation(self):
        """模拟完整用药流程"""
        calculator = ResistanceCalculator()

        # 创建菌株
        mrsa = Strain(
            id="MRSA",
            name="MRSA",
            full_name="耐甲氧西林金黄色葡萄球菌",
            strain_type="MRSA",
            resistance_rate=0.3,
            sensitivity={"drug_a": 0.8, "drug_b": 0.3}
        )

        # 创建科室
        dept = Department(
            id="ICU",
            name="重症医学科",
            initial_resistance_matrix={"MRSA": 0.3},
            patient_load=1.5,
            infection_pressure=1.2
        )

        # 创建药物
        drug_a = Drug(
            id="drug_a",
            name="药物A",
            category="category_a",
            efficacy=0.9,
            resistance_pressure=0.05
        )
        drug_b = Drug(
            id="drug_b",
            name="药物B",
            category="category_b",
            efficacy=0.6,
            resistance_pressure=0.1
        )

        # 敏感度映射
        sensitivity_map = {"MRSA": {"drug_a": 0.8, "drug_b": 0.3}}

        # 计算压力
        pressure_a = calculator.calculate_pressure(drug_a, mrsa)
        pressure_b = calculator.calculate_pressure(drug_b, mrsa)

        assert isinstance(pressure_a, float)
        assert isinstance(pressure_b, float)

        # 应用用药
        changes = calculator.calculate_resistance_change(
            dept, [(drug_a, 1.0), (drug_b, 1.0)], sensitivity_map
        )
        calculator.apply_resistance_change(dept, changes)

        # 验证更新
        assert 0.0 <= dept.get_resistance_rate("MRSA") <= 1.0

    def test_multi_strain_cross_resistance_spread(self):
        """测试多菌株交叉耐药传播"""
        calculator = ResistanceCalculator()

        # 创建多个菌株
        mrsa = Strain(
            id="MRSA",
            name="MRSA",
            full_name="MRSA",
            strain_type="MRSA",
            resistance_rate=0.3
        )
        mrse = Strain(
            id="MRSE",
            name="MRSE",
            full_name="MRSE",
            strain_type="MRSE",
            resistance_rate=0.2
        )

        # MRSA变化
        mrsa.update_resistance(0.5)  # MRSA耐药率上升

        # 计算对MRSE的影响
        impact = calculator.calculate_cross_resistance_impact(mrsa, mrse, 0.2)

        # 影响应该存在但较小
        assert 0 <= impact < 0.2
