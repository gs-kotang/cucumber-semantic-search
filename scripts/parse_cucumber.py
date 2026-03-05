"""Parse Cucumber feature files and extract scenarios using Gherkin parser."""

import os
from pathlib import Path
from typing import List, Dict
from gherkin.parser import Parser
from gherkin.token_scanner import TokenScanner


class CucumberParser:
    """Parser for Cucumber/Gherkin feature files."""
    
    def __init__(self, features_dir: str = "features"):
        """Initialize parser with features directory."""
        self.features_dir = Path(features_dir)
        self.parser = Parser()
    
    def parse_feature_file(self, feature_file: Path) -> List[Dict]:
        """Parse a single feature file and extract scenarios."""
        scenarios = []
        
        try:
            with open(feature_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse the Gherkin content
            gherkin_document = self.parser.parse(TokenScanner(content))
            
            if not gherkin_document or not gherkin_document.get('feature'):
                return scenarios
            
            feature = gherkin_document['feature']
            feature_name = feature.get('name', '')
            feature_description = self._extract_description(feature)
            
            # Extract scenarios
            if 'children' in feature:
                for child in feature['children']:
                    if 'scenario' in child:
                        scenario = child['scenario']
                        scenario_name = scenario.get('name', '')
                        steps = self._extract_steps(scenario)
                        
                        # Combine into scenario text (for embedding/search)
                        scenario_text = self._build_scenario_text(
                            feature_name,
                            scenario_name,
                            steps
                        )
                        # Raw Gherkin block (for RAG context so LLM sees real syntax)
                        scenario_gherkin = self._build_scenario_gherkin(
                            feature_name,
                            scenario_name,
                            scenario.get('steps', [])
                        )

                        scenarios.append({
                            'feature_file': feature_file.name,
                            'feature_name': feature_name,
                            'feature_description': feature_description,
                            'scenario_name': scenario_name,
                            'scenario_text': scenario_text,
                            'scenario_gherkin': scenario_gherkin,
                            'steps': steps
                        })
        
        except Exception as e:
            print(f"Error parsing {feature_file}: {e}")
        
        return scenarios
    
    def _extract_description(self, feature: Dict) -> str:
        """Extract feature description."""
        description = feature.get('description', '')
        if description:
            # Clean up description (remove leading/trailing whitespace, newlines)
            return ' '.join(description.strip().split())
        return ''
    
    def _extract_steps(self, scenario: Dict) -> List[str]:
        """Extract all steps from a scenario."""
        steps = []
        if 'steps' in scenario:
            for step in scenario['steps']:
                keyword = step.get('keyword', '').strip()
                text = step.get('text', '').strip()
                if text:
                    steps.append(f"{keyword} {text}")
        return steps
    
    def _build_scenario_text(self, feature_name: str, scenario_name: str, steps: List[str]) -> str:
        """Build a combined scenario text for embedding."""
        parts = []
        
        if feature_name:
            parts.append(feature_name)
        
        if scenario_name:
            parts.append(scenario_name)
        
        if steps:
            # Join all steps into a single string
            steps_text = ' '.join(steps)
            parts.append(steps_text)
        
        return '. '.join(parts)

    def _build_scenario_gherkin(
        self, feature_name: str, scenario_name: str, steps: List[Dict]
    ) -> str:
        """Build raw Gherkin block for this scenario (for RAG context)."""
        lines = []
        if feature_name:
            lines.append(f"Feature: {feature_name}")
        lines.append(f"  Scenario: {scenario_name}")
        for step in steps:
            keyword = step.get('keyword', '').strip()
            text = step.get('text', '').strip()
            if keyword and text:
                lines.append(f"    {keyword} {text}")
        return '\n'.join(lines) if lines else ''

    def parse_all_features(self) -> List[Dict]:
        """Parse all feature files in the features directory."""
        all_scenarios = []
        
        if not self.features_dir.exists():
            print(f"Features directory not found: {self.features_dir}")
            return all_scenarios
        
        # Find all .feature files
        feature_files = list(self.features_dir.glob("*.feature"))
        
        if not feature_files:
            print(f"No feature files found in {self.features_dir}")
            return all_scenarios
        
        print(f"Found {len(feature_files)} feature file(s)")
        
        for feature_file in feature_files:
            print(f"Parsing {feature_file.name}...")
            scenarios = self.parse_feature_file(feature_file)
            all_scenarios.extend(scenarios)
            print(f"  Extracted {len(scenarios)} scenario(s)")
        
        return all_scenarios


def main():
    """Main function for testing the parser."""
    import sys
    import os
    
    # Add parent directory to path for imports if running as script
    if __name__ == "__main__":
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from config import FEATURES_DIR
        features_dir = sys.argv[1] if len(sys.argv) > 1 else FEATURES_DIR
    else:
        features_dir = sys.argv[1] if len(sys.argv) > 1 else "features"
    
    parser = CucumberParser(features_dir)
    scenarios = parser.parse_all_features()
    
    print(f"\nTotal scenarios extracted: {len(scenarios)}")
    print("\n" + "="*80)
    
    for i, scenario in enumerate(scenarios, 1):
        print(f"\nScenario {i}:")
        print(f"  Feature File: {scenario['feature_file']}")
        print(f"  Feature Name: {scenario['feature_name']}")
        print(f"  Scenario Name: {scenario['scenario_name']}")
        print(f"  Scenario Text: {scenario['scenario_text']}")
        print(f"  Steps: {len(scenario['steps'])}")


if __name__ == "__main__":
    main()

