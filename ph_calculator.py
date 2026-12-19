"""
pH Calculator and Buffer Solution Analyzer

This module provides tools for calculating pH values for various chemical solutions,
including strong acids/bases, weak acids/bases, and buffer solutions.
It also calculates concentrations needed to create buffer solutions with specific pH values.
"""

import math


class pHCalculator:
    """
    A comprehensive pH calculator for various types of chemical solutions.
    """
    
    def __init__(self):
        """Initialize the pH calculator with water ionization constant."""
        self.Kw = 1.0e-14  # Water ionization constant at 25°C

    @staticmethod
    def _sigmoid_pow10(x):
        """Return 1 / (1 + 10**x) without floating-point overflow."""
        if x >= 0.0:
            if x > 300.0:
                return 0.0
            t = 10.0 ** (-x)
            return t / (1.0 + t)
        if x < -300.0:
            return 1.0
        return 1.0 / (1.0 + 10.0 ** x)

    def _water_charge_balance(self, pH):
        """Return [H+] - [OH-] = -2*sqrt(Kw)*sinh(ln(10)*(pH - pKw/2))."""
        pKw = -math.log10(self.Kw)
        u = math.log(10.0) * (pH - 0.5 * pKw)
        if u > 700.0:
            return -math.inf
        if u < -700.0:
            return math.inf
        return -2.0 * math.sqrt(self.Kw) * math.sinh(u)

    def _solve_acid_base_ph(self, pKa, acid_conc, base_conc):
        """
        Solve exact charge balance for a monoprotic weak acid HA and conjugate
        base salt A- in water:
            [H+] - Kw/[H+] + c_base * alpha_0(pH) - c_acid * alpha_1(pH) = 0
        """
        pKw = -math.log10(self.Kw)

        def residual(pH):
            water = self._water_charge_balance(pH)
            if not math.isfinite(water):
                return water
            alpha_0 = self._sigmoid_pow10(pH - pKa)
            alpha_1 = self._sigmoid_pow10(pKa - pH)
            return water + base_conc * alpha_0 - acid_conc * alpha_1

        lo = -2.0
        step = 2.0
        while residual(lo) < 0.0:
            lo -= step
            step *= 2.0

        hi = pKw + 2.0
        step = 2.0
        while residual(hi) > 0.0:
            hi += step
            step *= 2.0

        for _ in range(120):
            mid = 0.5 * (lo + hi)
            if mid == lo or mid == hi:
                return mid
            val = residual(mid)
            if val == 0.0:
                return mid
            if val > 0.0:
                lo = mid
            else:
                hi = mid

        return 0.5 * (lo + hi)

    def strong_acid_ph(self, concentration):
        """
        Calculate pH of a strong acid solution including water autoionization.

        Solves [H+]^2 - C*[H+] - Kw = 0.

        Args:
            concentration (float): Molar concentration of the strong acid (M)

        Returns:
            float: pH value

        Raises:
            ValueError: If concentration is not positive or not finite
        """
        if not math.isfinite(concentration) or concentration <= 0:
            raise ValueError("Concentration must be positive")

        half_c = 0.5 * concentration
        H_plus = half_c + math.hypot(half_c, math.sqrt(self.Kw))
        return -math.log10(H_plus)

    def strong_base_ph(self, concentration):
        """
        Calculate pH of a strong base solution including water autoionization.

        Solves [OH-]^2 - C*[OH-] - Kw = 0.

        Args:
            concentration (float): Molar concentration of the strong base (M)

        Returns:
            float: pH value

        Raises:
            ValueError: If concentration is not positive or not finite
        """
        if not math.isfinite(concentration) or concentration <= 0:
            raise ValueError("Concentration must be positive")

        pKw = -math.log10(self.Kw)
        half_c = 0.5 * concentration
        OH_minus = half_c + math.hypot(half_c, math.sqrt(self.Kw))
        pOH = -math.log10(OH_minus)
        return pKw - pOH

    def weak_acid_ph(self, concentration, Ka):
        """
        Calculate pH of a weak acid solution by exact charge balance.

        Args:
            concentration (float): Molar concentration of the weak acid (M)
            Ka (float): Acid dissociation constant

        Returns:
            float: pH value

        Raises:
            ValueError: If concentration or Ka is not positive or not finite
        """
        if not (math.isfinite(concentration) and math.isfinite(Ka)) or concentration <= 0 or Ka <= 0:
            raise ValueError("Concentration and Ka must be positive")

        return self._solve_acid_base_ph(-math.log10(Ka), concentration, 0.0)

    def weak_base_ph(self, concentration, Kb):
        """
        Calculate pH of a weak base solution by exact charge balance.

        Args:
            concentration (float): Molar concentration of the weak base (M)
            Kb (float): Base dissociation constant

        Returns:
            float: pH value

        Raises:
            ValueError: If concentration or Kb is not positive or not finite
        """
        if not (math.isfinite(concentration) and math.isfinite(Kb)) or concentration <= 0 or Kb <= 0:
            raise ValueError("Concentration and Kb must be positive")

        pKw = -math.log10(self.Kw)
        pOH = self._solve_acid_base_ph(-math.log10(Kb), concentration, 0.0)
        return pKw - pOH

    def henderson_hasselbalch(self, pKa, acid_conc, base_conc):
        """
        Calculate pH of a monoprotic buffer solution by exact charge balance.

        Reduces to pH = pKa + log10([A-]/[HA]) when [H+] and [OH-] are
        negligible compared to [HA] and [A-].

        Args:
            pKa (float): pKa value of the weak acid
            acid_conc (float): Concentration of weak acid (HA) in M
            base_conc (float): Concentration of conjugate base (A-) in M

        Returns:
            float: pH value

        Raises:
            ValueError: If concentrations are not positive or inputs are not finite
        """
        if (
            not (math.isfinite(pKa) and math.isfinite(acid_conc) and math.isfinite(base_conc))
            or acid_conc <= 0
            or base_conc <= 0
        ):
            raise ValueError("Acid and base concentrations must be positive")

        return self._solve_acid_base_ph(pKa, acid_conc, base_conc)

    def buffer_capacity(self, acid_conc, base_conc, pKa=None):
        """
        Calculate the Van Slyke buffer capacity (mol/(L*pH)):

            beta = ln(10) * (C_T * Ka * [H+] / (Ka + [H+])^2 + [H+] + Kw / [H+])

        When pKa is omitted, the species term uses the nominal [HA]/[A-]
        composition (ln(10) * [HA]*[A-] / ([HA] + [A-])) without solving for
        [H+] and [OH-] contributions.

        Args:
            acid_conc (float): Concentration of weak acid (HA) in M
            base_conc (float): Concentration of conjugate base (A-) in M
            pKa (float, optional): pKa of the weak acid for exact equilibrium
                pH and water-ion contributions.

        Returns:
            float: Van Slyke buffer capacity in mol/(L*pH)

        Raises:
            ValueError: If concentrations are negative or inputs are not finite
        """
        if not (math.isfinite(acid_conc) and math.isfinite(base_conc)) or acid_conc < 0 or base_conc < 0:
            raise ValueError("Acid and base concentrations must be non-negative")

        total = acid_conc + base_conc
        if pKa is not None:
            if not math.isfinite(pKa):
                raise ValueError("pKa must be finite")
            pKw = -math.log10(self.Kw)
            pH = self._solve_acid_base_ph(pKa, acid_conc, base_conc)
            alpha_0 = self._sigmoid_pow10(pH - pKa)
            alpha_1 = self._sigmoid_pow10(pKa - pH)
            H_plus = 10.0 ** (-pH) if -pH <= 300.0 else math.inf
            OH_minus = 10.0 ** (pH - pKw) if pH - pKw <= 300.0 else math.inf
            return math.log(10.0) * (total * alpha_0 * alpha_1 + H_plus + OH_minus)

        if total == 0.0:
            return math.log(10.0) * 2.0 * math.sqrt(self.Kw)
        return math.log(10.0) * (acid_conc * base_conc / total)

    def buffer_preparation(self, target_pH, pKa, total_volume, total_concentration):
        """
        Calculate the concentrations needed to prepare a buffer solution with a specific pH
        using exact charge balance.

        Args:
            target_pH (float): Desired pH value
            pKa (float): pKa value of the weak acid
            total_volume (float): Total volume of the buffer solution in liters
            total_concentration (float): Total molar concentration of buffering species in M

        Returns:
            dict: Dictionary containing:
                - 'acid_concentration': Concentration of weak acid (M)
                - 'base_concentration': Concentration of conjugate base (M)
                - 'acid_moles': Moles of weak acid needed
                - 'base_moles': Moles of conjugate base needed
                - 'ratio': Base to acid ratio

        Raises:
            ValueError: If parameters are invalid or target_pH cannot be reached
                using only the weak acid and its conjugate base salt
        """
        if (
            not (
                math.isfinite(target_pH)
                and math.isfinite(pKa)
                and math.isfinite(total_volume)
                and math.isfinite(total_concentration)
            )
            or total_concentration <= 0
            or total_volume <= 0
        ):
            raise ValueError("Total concentration and volume must be positive")

        alpha_0 = self._sigmoid_pow10(target_pH - pKa)
        alpha_1 = self._sigmoid_pow10(pKa - target_pH)
        net_h = self._water_charge_balance(target_pH)

        acid_conc = total_concentration * alpha_0 + net_h
        base_conc = total_concentration * alpha_1 - net_h

        if not (math.isfinite(acid_conc) and math.isfinite(base_conc)) or acid_conc <= 0.0 or base_conc <= 0.0:
            min_pH = self._solve_acid_base_ph(pKa, total_concentration, 0.0)
            max_pH = self._solve_acid_base_ph(pKa, 0.0, total_concentration)
            raise ValueError(
                f"Target pH {target_pH:.4f} is outside the achievable range "
                f"({min_pH:.4f}, {max_pH:.4f}) for pKa={pKa:.4f} at {total_concentration} M"
            )

        ratio = base_conc / acid_conc
        acid_moles = acid_conc * total_volume
        base_moles = base_conc * total_volume

        return {
            'acid_concentration': acid_conc,
            'base_concentration': base_conc,
            'acid_moles': acid_moles,
            'base_moles': base_moles,
            'ratio': ratio
        }
    
    def Ka_from_pKa(self, pKa):
        """
        Convert pKa to Ka.
        
        Args:
            pKa (float): pKa value
            
        Returns:
            float: Ka value
        """
        return 10 ** (-pKa)
    
    def pKa_from_Ka(self, Ka):
        """
        Convert Ka to pKa.
        
        Args:
            Ka (float): Ka value
            
        Returns:
            float: pKa value
            
        Raises:
            ValueError: If Ka is not positive
        """
        if Ka <= 0:
            raise ValueError("Ka must be positive")
        return -math.log10(Ka)
    
    def Kb_from_Ka(self, Ka):
        """
        Calculate Kb from Ka using the relationship Ka * Kb = Kw.
        
        Args:
            Ka (float): Acid dissociation constant
            
        Returns:
            float: Base dissociation constant
            
        Raises:
            ValueError: If Ka is not positive
        """
        if Ka <= 0:
            raise ValueError("Ka must be positive")
        return self.Kw / Ka
    
    def Ka_from_Kb(self, Kb):
        """
        Calculate Ka from Kb using the relationship Ka * Kb = Kw.
        
        Args:
            Kb (float): Base dissociation constant
            
        Returns:
            float: Acid dissociation constant
            
        Raises:
            ValueError: If Kb is not positive
        """
        if Kb <= 0:
            raise ValueError("Kb must be positive")
        return self.Kw / Kb
    
    def Kb_from_pKb(self, pKb):
        """
        Convert pKb to Kb.
        
        Args:
            pKb (float): pKb value
            
        Returns:
            float: Kb value
        """
        return 10 ** (-pKb)
    
    def pKb_from_Kb(self, Kb):
        """
        Convert Kb to pKb.
        
        Args:
            Kb (float): Kb value
            
        Returns:
            float: pKb value
            
        Raises:
            ValueError: If Kb is not positive
        """
        if Kb <= 0:
            raise ValueError("Kb must be positive")
        return -math.log10(Kb)


# Common acid/base constants
COMMON_ACIDS = {
    'acetic_acid': {'name': 'Acetic Acid (CH3COOH)', 'pKa': 4.76},
    'formic_acid': {'name': 'Formic Acid (HCOOH)', 'pKa': 3.75},
    'benzoic_acid': {'name': 'Benzoic Acid (C6H5COOH)', 'pKa': 4.20},
    'carbonic_acid': {'name': 'Carbonic Acid (H2CO3)', 'pKa': 6.35},  # first pKa
    'phosphoric_acid': {'name': 'Phosphoric Acid (H3PO4)', 'pKa': 2.15},  # first pKa
    'citric_acid': {'name': 'Citric Acid', 'pKa': 3.13},  # first pKa
}

COMMON_BASES = {
    'ammonia': {'name': 'Ammonia (NH3)', 'pKb': 4.75},
    'methylamine': {'name': 'Methylamine (CH3NH2)', 'pKb': 3.36},
    'pyridine': {'name': 'Pyridine (C5H5N)', 'pKb': 8.75},
}
