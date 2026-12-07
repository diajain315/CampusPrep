import React from 'react';

interface BrandLogoProps {
  className?: string;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({ className = 'w-8 h-8' }) => {
  return (
    <img
      src="/logo.png"
      alt="CampusPrep logo"
      className={`object-contain select-none ${className}`}
    />
  );
};
