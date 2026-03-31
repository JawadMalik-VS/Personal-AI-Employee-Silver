"""
LinkedIn Auto-Poster - Creates and schedules LinkedIn posts
Generates business content based on company goals and achievements
"""

import os
import logging
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import random


class LinkedInAutoPoster:
    """Automatically generates and schedules LinkedIn posts"""
    
    def __init__(self, vault_path: str):
        """
        Initialize LinkedIn Auto-Poster
        
        Args:
            vault_path: Path to Obsidian vault
        """
        self.vault_path = Path(vault_path)
        self.posts_dir = self.vault_path / 'Social' / 'LinkedIn'
        self.drafts_dir = self.posts_dir / 'Drafts'
        self.scheduled_dir = self.posts_dir / 'Scheduled'
        self.published_dir = self.posts_dir / 'Published'
        
        # Ensure directories exist
        for dir_path in [self.posts_dir, self.drafts_dir, self.scheduled_dir, self.published_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Content templates
        self.templates = self._load_templates()
        
        # Load business goals for context
        self.business_goals = self._load_business_goals()
    
    def _load_templates(self) -> Dict:
        """Load content templates"""
        return {
            'achievement': {
                'template': '''🎉 {achievement}

We're excited to share this milestone with our network!

#Business #Growth #{hashtag}''',
                'hashtags': ['Milestone', 'Success', 'Business', 'Growth', 'Achievement']
            },
            'insight': {
                'template': '''💡 Industry Insight: {insight}

What's your experience with this? Share your thoughts below!

#IndustryInsights #ThoughtLeadership #{hashtag}''',
                'hashtags': ['Leadership', 'Innovation', 'Business', 'Strategy', 'Insights']
            },
            'project': {
                'template': '''🚀 Project Update: {project_name}

{project_description}

We're making great progress! Stay tuned for more updates.

#ProjectUpdate #Innovation #{hashtag}''',
                'hashtags': ['Project', 'Development', 'Innovation', 'Tech', 'Business']
            },
            'tip': {
                'template': '''📌 Quick Tip: {tip}

Try this in your next project!

#Tips #{hashtag} #Productivity''',
                'hashtags': ['Tips', 'Productivity', 'BestPractices', 'Professional', 'Advice']
            },
            'question': {
                'template': '''❓ Question for my network: {question}

I'd love to hear your perspectives!

#Discussion #Network #{hashtag}''',
                'hashtags': ['Discussion', 'Community', 'Networking', 'Business', 'Learning']
            }
        }
    
    def _load_business_goals(self) -> Dict:
        """Load business goals from vault"""
        goals_file = self.vault_path / 'Business_Goals.md'
        if goals_file.exists():
            try:
                content = goals_file.read_text()
                # Simple parsing - in production, use proper YAML frontmatter parser
                return {
                    'content': content,
                    'loaded': True
                }
            except Exception as e:
                self.logger.error(f'Error loading business goals: {e}')
        
        return {'content': '', 'loaded': False}
    
    def generate_post(self, post_type: str = 'insight', context: Optional[Dict] = None) -> str:
        """
        Generate a LinkedIn post
        
        Args:
            post_type: Type of post (achievement, insight, project, tip, question)
            context: Optional context dictionary with specific content
            
        Returns:
            Generated post content
        """
        if post_type not in self.templates:
            self.logger.error(f'Unknown post type: {post_type}')
            return None
        
        template_data = self.templates[post_type]
        template = template_data['template']
        hashtags = template_data['hashtags']
        
        # Generate content based on type
        if post_type == 'achievement':
            content = context.get('achievement', 'Reached a new milestone') if context else 'Reached a new milestone'
        elif post_type == 'insight':
            content = context.get('insight', 'Industry trends are evolving rapidly') if context else 'Industry trends are evolving rapidly'
        elif post_type == 'project':
            content = context.get('project_name', 'New Project') if context else 'New Project'
        elif post_type == 'tip':
            content = context.get('tip', 'Break complex tasks into smaller chunks') if context else 'Break complex tasks into smaller chunks'
        elif post_type == 'question':
            content = context.get('question', 'What tools do you use for project management?') if context else 'What tools do you use for project management?'
        
        # Select random hashtag
        hashtag = random.choice(hashtags)
        
        # Fill template
        post = template.format(
            achievement=content if post_type == 'achievement' else '',
            insight=content if post_type == 'insight' else '',
            project_name=content if post_type == 'project' else '',
            project_description=context.get('project_description', '') if context and post_type == 'project' else '',
            tip=content if post_type == 'tip' else '',
            question=content if post_type == 'question' else '',
            hashtag=hashtag
        )
        
        return post
    
    def create_draft(self, post_type: str = 'insight', context: Optional[Dict] = None) -> Optional[Path]:
        """
        Create a draft post file
        
        Args:
            post_type: Type of post
            context: Optional context
            
        Returns:
            Path to draft file
        """
        post_content = self.generate_post(post_type, context)
        if not post_content:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'DRAFT_{post_type}_{timestamp}.md'
        filepath = self.drafts_dir / filename
        
        content = f'''---
type: linkedin_post
status: draft
created: {datetime.now().isoformat()}
post_type: {post_type}
requires_approval: true
---

# LinkedIn Post Draft

## Type
{post_type.title()}

## Created
{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

---

{post_content}

---

## Approval Required

This post requires human approval before publishing.

### To Approve
1. Review the content above
2. Edit if needed
3. Move this file to /Scheduled folder
4. Use LinkedIn or MCP server to publish

### To Reject
Move this file to /Rejected folder or delete.

---
*Generated by AI Employee LinkedIn Auto-Poster*
'''
        
        filepath.write_text(content)
        self.logger.info(f'Created draft: {filename}')
        return filepath
    
    def generate_weekly_content(self) -> List[Path]:
        """
        Generate a week's worth of LinkedIn posts
        Recommended: 2-3 posts per week for business
        """
        self.logger.info('Generating weekly LinkedIn content...')
        
        # Mix of post types for variety
        post_schedule = [
            {'type': 'insight', 'day': 'Monday'},
            {'type': 'achievement', 'day': 'Wednesday'},
            {'type': 'tip', 'day': 'Friday'},
        ]
        
        drafts = []
        for post_config in post_schedule:
            draft = self.create_draft(post_type=post_config['type'])
            if draft:
                drafts.append(draft)
        
        # Create schedule summary
        self._create_weekly_schedule(post_schedule, drafts)
        
        return drafts
    
    def _create_weekly_schedule(self, schedule: List[Dict], drafts: List[Path]):
        """Create a weekly schedule file"""
        timestamp = datetime.now().strftime('%Y%m%d')
        schedule_file = self.posts_dir / f'WEEKLY_SCHEDULE_{timestamp}.md'
        
        content = f'''---
type: content_schedule
created: {datetime.now().isoformat()}
week_of: {datetime.now().strftime('%Y-%m-%d')}
---

# Weekly LinkedIn Content Schedule

## Schedule

| Day | Post Type | Status | File |
|-----|-----------|--------|------|
'''
        
        for i, item in enumerate(schedule):
            draft_name = drafts[i].name if i < len(drafts) else 'Not created'
            content += f"| {item['day']} | {item['type'].title()} | Draft | {draft_name} |\n"
        
        content += f'''

## Instructions

1. Review each draft in the /Drafts folder
2. Edit content as needed
3. Move approved posts to /Scheduled
4. Publish using LinkedIn or MCP server
5. Move published posts to /Published

---
*Generated by AI Employee*
'''
        
        schedule_file.write_text(content)
        self.logger.info(f'Created weekly schedule: {schedule_file.name}')
    
    def create_approval_request(self, draft_path: Path) -> Optional[Path]:
        """
        Create an approval request for a draft post
        
        Args:
            draft_path: Path to draft file
            
        Returns:
            Path to approval request file
        """
        if not draft_path.exists():
            return None
        
        content = draft_path.read_text()
        
        # Create approval file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        approval_file = self.vault_path / 'Pending_Approval' / f'LINKEDIN_POST_{timestamp}.md'
        
        approval_content = f'''---
type: approval_request
action: linkedin_post
draft_file: {draft_path.name}
created: {datetime.now().isoformat()}
status: pending
---

# LinkedIn Post Approval Request

## Draft Content

{content}

---

## To Approve
1. Review the post content above
2. Move this file to /Approved folder
3. Post will be published to LinkedIn

## To Request Changes
1. Add comments below
2. Move back to /Drafts folder

## To Reject
Move this file to /Rejected folder

---
*Created by AI Employee LinkedIn Auto-Poster*
'''
        
        approval_file.write_text(approval_content)
        self.logger.info(f'Created approval request: {approval_file.name}')
        return approval_file


def main():
    """Run LinkedIn Auto-Poster standalone"""
    import argparse
    
    parser = argparse.ArgumentParser(description='LinkedIn Auto-Poster for AI Employee')
    parser.add_argument('--vault', required=True, help='Path to Obsidian vault')
    parser.add_argument('--type', choices=['insight', 'achievement', 'project', 'tip', 'question'],
                       default='insight', help='Type of post to create')
    parser.add_argument('--weekly', action='store_true', help='Generate weekly content')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    poster = LinkedInAutoPoster(vault_path=args.vault)
    
    if args.weekly:
        drafts = poster.generate_weekly_content()
        print(f'Generated {len(drafts)} draft posts')
        for draft in drafts:
            print(f'  - {draft.name}')
    else:
        draft = poster.create_draft(post_type=args.type)
        if draft:
            print(f'Created draft: {draft.name}')
            print(f'Location: {draft}')


if __name__ == '__main__':
    main()
