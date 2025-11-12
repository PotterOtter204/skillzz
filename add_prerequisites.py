#!/usr/bin/env python3
"""
Script to add appropriate prerequisites to skills in skills.json
Based on pedagogical progression and mathematical concept dependencies
"""
import json
import re
from typing import List, Dict, Set, Tuple

def parse_id(skill_id: str) -> Tuple:
    """Parse skill ID like '1.N.1.1' into (grade, strand, outcome, skill_num)"""
    parts = skill_id.split('.')
    if len(parts) == 4:
        return (int(parts[0]), parts[1], int(parts[2]), int(parts[3]))
    return None

def get_outcome_code(skill_id: str) -> str:
    """Get outcome code from skill ID (e.g., '1.N.1.1' -> '1.N.1')"""
    parts = skill_id.split('.')
    if len(parts) >= 3:
        return f"{parts[0]}.{parts[1]}.{parts[2]}"
    return ""

def add_prerequisites_within_outcome(skills_by_outcome: Dict, skills_by_id: Dict) -> None:
    """Add prerequisites for skills within the same outcome"""

    for outcome_code, skills in skills_by_outcome.items():
        # Sort skills by skill number
        skills_sorted = sorted(skills, key=lambda s: parse_id(s['id'])[3])

        for i, skill in enumerate(skills_sorted):
            skill_id = skill['id']
            parsed = parse_id(skill_id)
            if not parsed:
                continue

            grade, strand, outcome_num, skill_num = parsed
            skill_text = skill['skill'].lower()
            prereqs = set(skill.get('prerequisites', []))

            # Look at previous skills in same outcome
            for j in range(i):
                prev_skill = skills_sorted[j]
                prev_id = prev_skill['id']
                prev_text = prev_skill['skill'].lower()

                # Specific rules based on skill descriptions

                # Rule: Backward counting requires forward counting
                if 'backward' in skill_text and 'forward' in prev_text:
                    prereqs.add(prev_id)

                # Rule: Skip counting progression (2s before 5s before 10s)
                if 'skip-count by 5' in skill_text and 'skip-count by 2' in prev_text:
                    prereqs.add(prev_id)
                elif 'skip-count by 10' in skill_text:
                    if 'skip-count by 2' in prev_text or 'skip-count by 5' in prev_text:
                        prereqs.add(prev_id)

                # Rule: Recording/writing requires reading/recognizing
                if ('record' in skill_text or 'write' in skill_text) and 'read' in prev_text:
                    prereqs.add(prev_id)

                # Rule: Two more/less requires one more/less
                if 'two more' in skill_text and 'one more' in prev_text:
                    prereqs.add(prev_id)
                elif 'two less' in skill_text and 'one less' in prev_text:
                    prereqs.add(prev_id)

                # Rule: Representing requires identifying
                if 'represent' in skill_text and 'identify' in prev_text:
                    # Check if they're about the same concept
                    concepts = ['ten frame', 'number', 'quantity', 'arrangement']
                    if any(c in skill_text and c in prev_text for c in concepts):
                        prereqs.add(prev_id)

                # Rule: Error identification requires understanding the concept
                if 'error' in skill_text or 'correct' in skill_text:
                    if j == i - 1:  # Immediate predecessor
                        prereqs.add(prev_id)

                # Rule: Describing relationships requires identifying
                if 'describe' in skill_text and 'identify' in prev_text:
                    prereqs.add(prev_id)

                # Rule: Counting on/from requires basic counting
                if 'counting on' in skill_text or 'starting from' in skill_text:
                    if 'count' in prev_text and 'on' not in prev_text:
                        prereqs.add(prev_id)

                # Rule: Using groups requires understanding groups
                if 'using groups' in skill_text or 'equal groups' in skill_text:
                    if 'group' in prev_text and j < i - 1:
                        prereqs.add(prev_id)

                # Rule: Partitioning requires representing
                if 'partition' in skill_text and 'represent' in prev_text:
                    prereqs.add(prev_id)

                # Rule: Compatible pairs requires partitioning
                if 'compatible' in skill_text or 'pairs' in skill_text:
                    if 'partition' in prev_text:
                        prereqs.add(prev_id)

                # Rule: Number line placement requires understanding numbers
                if 'number line' in skill_text:
                    if 'represent' in prev_text or 'read' in prev_text:
                        prereqs.add(prev_id)

                # Rule: Comparing requires building/understanding sets
                if 'compare' in skill_text:
                    if 'build' in prev_text or 'set' in prev_text:
                        if j >= i - 3:  # Recent prerequisites
                            prereqs.add(prev_id)

                # Rule: Problem solving requires understanding operations
                if 'problem' in skill_text or 'story' in skill_text:
                    if i - j <= 2:  # Close predecessors
                        prereqs.add(prev_id)

                # Rule: Estimating requires understanding the quantity
                if 'estimate' in skill_text:
                    if 'identify' in prev_text or 'compare' in prev_text:
                        if j >= i - 2:
                            prereqs.add(prev_id)

                # Rule: Explaining requires doing/selecting
                if 'explain' in skill_text:
                    if 'select' in prev_text or 'estimate' in prev_text:
                        if j == i - 1:
                            prereqs.add(prev_id)

                # Rule: Sequential conceptual skills - add immediate predecessor if very related
                if j == i - 1:
                    # Check for shared key concepts
                    key_concepts = ['addition', 'subtract', 'multiply', 'divide', 'fraction',
                                   'decimal', 'place value', 'digit', 'regroup', 'pattern',
                                   'equation', 'variable', 'expression', 'percent', 'ratio',
                                   'measure', 'area', 'perimeter', 'volume', 'angle', 'triangle',
                                   'quadrilateral', 'circle', 'data', 'graph', 'probability']

                    shared = any(concept in skill_text and concept in prev_text
                                for concept in key_concepts)

                    if shared and len(prereqs) < 3:  # Don't add if already have many prereqs
                        prereqs.add(prev_id)

            skill['prerequisites'] = sorted(list(prereqs))

def add_cross_outcome_prerequisites(skills: List[Dict], skills_by_id: Dict) -> None:
    """Add prerequisites across different outcomes within same grade"""

    # Group by grade and strand
    by_grade_strand = {}
    for skill in skills:
        parsed = parse_id(skill['id'])
        if parsed:
            grade, strand, outcome, _ = parsed
            key = (grade, strand)
            if key not in by_grade_strand:
                by_grade_strand[key] = []
            by_grade_strand[key].append(skill)

    for skill in skills:
        parsed = parse_id(skill['id'])
        if not parsed:
            continue

        grade, strand, outcome_num, skill_num = parsed
        skill_text = skill['skill'].lower()
        prereqs = set(skill.get('prerequisites', []))

        # Look at other outcomes in same grade/strand
        same_grade_skills = by_grade_strand.get((grade, strand), [])

        for other_skill in same_grade_skills:
            other_parsed = parse_id(other_skill['id'])
            if not other_parsed:
                continue

            other_grade, other_strand, other_outcome, other_skill_num = other_parsed

            # Skip same outcome (already handled)
            if other_outcome == outcome_num:
                continue

            # Only look at earlier outcomes
            if other_outcome >= outcome_num:
                continue

            other_text = other_skill['skill'].lower()

            # Rule: Subtraction requires addition understanding
            if 'subtract' in skill_text and 'add' in other_text:
                if not 'subtract' in other_text:  # Pure addition skill
                    prereqs.add(other_skill['id'])
                    break  # Only need one foundational addition skill

            # Rule: Multiplication requires addition
            if 'multiply' in skill_text or 'product' in skill_text:
                if 'add' in other_text and other_outcome < outcome_num - 1:
                    prereqs.add(other_skill['id'])
                    break

            # Rule: Division requires multiplication
            if 'divid' in skill_text or 'quotient' in skill_text:
                if 'multiply' in other_text or 'product' in other_text:
                    prereqs.add(other_skill['id'])
                    break

            # Rule: Multi-digit operations require place value
            if 'digit' in skill_text and ('add' in skill_text or 'subtract' in skill_text):
                if 'place value' in other_text or ('tens' in other_text and 'ones' in other_text):
                    prereqs.add(other_skill['id'])
                    break

            # Rule: Comparing numbers requires understanding sequence
            if 'compare' in skill_text and 'number' in skill_text:
                if 'sequence' in other_text or 'order' in other_text:
                    prereqs.add(other_skill['id'])
                    break

            # Rule: Ordering requires comparing
            if 'order' in skill_text:
                if 'compare' in other_text and other_outcome == outcome_num - 1:
                    prereqs.add(other_skill['id'])

            # Rule: Problem solving with operations requires the operation itself
            if 'problem' in skill_text or 'story' in skill_text:
                operations = [('add', 'add'), ('subtract', 'subtract'),
                             ('multiply', 'multiply'), ('divid', 'divid')]
                for skill_op, other_op in operations:
                    if skill_op in skill_text and other_op in other_text:
                        if 'problem' not in other_text:  # Don't link problems to problems
                            prereqs.add(other_skill['id'])
                            break

        skill['prerequisites'] = sorted(list(prereqs))

def add_cross_grade_prerequisites(skills: List[Dict], skills_by_id: Dict) -> None:
    """Add prerequisites from previous grades"""

    # Group by grade, strand, and outcome
    by_grade_strand_outcome = {}
    for skill in skills:
        parsed = parse_id(skill['id'])
        if parsed:
            grade, strand, outcome, _ = parsed
            key = (grade, strand, outcome)
            if key not in by_grade_strand_outcome:
                by_grade_strand_outcome[key] = []
            by_grade_strand_outcome[key].append(skill)

    for skill in skills:
        parsed = parse_id(skill['id'])
        if not parsed:
            continue

        grade, strand, outcome_num, skill_num = parsed

        # Only add cross-grade for grade 2+
        if grade < 2:
            continue

        skill_text = skill['skill'].lower()
        prereqs = set(skill.get('prerequisites', []))

        # Look at previous grade, same strand
        prev_grade = grade - 1

        # Find related skills from previous grade
        for prev_key in by_grade_strand_outcome:
            prev_grade_val, prev_strand, prev_outcome = prev_key

            if prev_grade_val != prev_grade or prev_strand != strand:
                continue

            prev_skills = by_grade_strand_outcome[prev_key]

            for prev_skill in prev_skills:
                prev_text = prev_skill['skill'].lower()
                prev_id = prev_skill['id']

                # Rule: Counting to higher ranges builds on lower ranges
                if 'recite' in skill_text or 'count forward' in skill_text:
                    if 'recite' in prev_text or 'count forward' in prev_text:
                        # Extract number ranges
                        import re
                        skill_nums = re.findall(r'\d+', skill['skill'])
                        prev_nums = re.findall(r'\d+', prev_skill['skill'])
                        if skill_nums and prev_nums:
                            if int(skill_nums[-1]) > int(prev_nums[-1]):
                                prereqs.add(prev_id)
                                break

                # Rule: Operations with larger numbers build on smaller
                operations = ['add', 'subtract', 'multiply', 'divid']
                for op in operations:
                    if op in skill_text and op in prev_text:
                        # Higher grade builds on lower grade
                        prereqs.add(prev_id)
                        break

                # Rule: Place value with more digits builds on fewer
                if 'place value' in skill_text and 'place value' in prev_text:
                    if 'hundreds' in skill_text and 'tens' in prev_text:
                        prereqs.add(prev_id)
                        break
                    elif 'thousands' in skill_text:
                        prereqs.add(prev_id)
                        break

                # Rule: Fractions build on previous fraction understanding
                if 'fraction' in skill_text and 'fraction' in prev_text:
                    if 'represent' in prev_text or 'identify' in prev_text:
                        prereqs.add(prev_id)
                        break

                # Rule: Decimals build on previous decimal understanding
                if 'decimal' in skill_text and 'decimal' in prev_text:
                    prereqs.add(prev_id)
                    break

                # Rule: Measurement builds grade-to-grade
                if any(word in skill_text for word in ['measure', 'length', 'area', 'volume', 'capacity']):
                    if any(word in prev_text for word in ['measure', 'length', 'area', 'volume', 'capacity']):
                        if prev_outcome <= outcome_num:
                            prereqs.add(prev_id)
                            break

        # Limit cross-grade prerequisites to avoid too many
        cross_grade = [p for p in prereqs if parse_id(p)[0] < grade]
        if len(cross_grade) > 3:
            # Keep only the most recent cross-grade prerequisites
            cross_grade.sort(key=lambda x: parse_id(x)[0], reverse=True)
            same_grade = [p for p in prereqs if parse_id(p)[0] == grade]
            prereqs = set(same_grade + cross_grade[:2])

        skill['prerequisites'] = sorted(list(prereqs))

def main():
    print("Loading skills.json...")
    with open('/home/user/skillzz/skills.json', 'r') as f:
        skills = json.load(f)

    print(f"Loaded {len(skills)} skills")

    # Count existing prerequisites
    existing = sum(1 for s in skills if s.get('prerequisites'))
    print(f"Skills with existing prerequisites: {existing}")

    # Create lookup dictionaries
    skills_by_id = {s['id']: s for s in skills}
    skills_by_outcome = {}

    for skill in skills:
        outcome = skill['outcome_code']
        if outcome not in skills_by_outcome:
            skills_by_outcome[outcome] = []
        skills_by_outcome[outcome].append(skill)

    print("\nAdding prerequisites within same outcome...")
    add_prerequisites_within_outcome(skills_by_outcome, skills_by_id)

    print("Adding cross-outcome prerequisites...")
    add_cross_outcome_prerequisites(skills, skills_by_id)

    print("Adding cross-grade prerequisites...")
    add_cross_grade_prerequisites(skills, skills_by_id)

    # Count updated prerequisites
    updated = sum(1 for s in skills if s.get('prerequisites'))
    print(f"\nSkills with prerequisites after update: {updated}")

    # Statistics
    prereq_counts = {}
    for skill in skills:
        count = len(skill.get('prerequisites', []))
        prereq_counts[count] = prereq_counts.get(count, 0) + 1

    print("\nPrerequisite distribution:")
    for count in sorted(prereq_counts.keys()):
        print(f"  {count} prerequisites: {prereq_counts[count]} skills")

    # Save updated file
    print("\nSaving updated skills.json...")
    with open('/home/user/skillzz/skills.json', 'w') as f:
        json.dump(skills, f, indent=4)

    print("Successfully updated skills.json!")

    # Show some examples
    print("\nExample prerequisites added:")
    examples = 0
    for skill in skills:
        if skill.get('prerequisites') and examples < 5:
            print(f"\n{skill['id']}: {skill['skill'][:70]}...")
            print(f"  Prerequisites: {skill['prerequisites']}")
            examples += 1

if __name__ == "__main__":
    main()
