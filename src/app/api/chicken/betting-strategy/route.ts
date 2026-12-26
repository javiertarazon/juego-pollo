import { NextRequest, NextResponse } from 'next/server';
import { db } from '@/lib/db';

export async function POST(request: NextRequest) {
  try {
    const { boneCount = 4 } = await request.json();

    // Get last 50 REAL games for win/loss streak analysis
    const recentGames = await db.chickenGame.findMany({
      where: {
        boneCount,
        isSimulated: false,
      },
      orderBy: { createdAt: 'desc' },
      take: 50,
    });

    // Get user's current streak
    const streakData = calculateCurrentStreak(recentGames);

    return NextResponse.json({
      streak: {
        currentWins: streakData.consecutiveWins,
        currentLosses: streakData.consecutiveLosses,
        last5Games: streakData.last5Games,
        last10Games: streakData.last10Games,
      },
      betting: null,
      positions: null,
      optimalStrategy: null,
      riskManagement: null,
      interpretation: 'Las rachas y frecuencias describen resultados pasados; no son recomendaciones de apuesta ni predicen el siguiente tablero.',
    });
  } catch (error) {
    console.error('Error in betting strategy:', error);
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

interface StreakData {
  consecutiveWins: number;
  consecutiveLosses: number;
  last5Games: { wins: number; losses: number };
  last10Games: { wins: number; losses: number };
}

function calculateCurrentStreak(games: any[]): StreakData {
  let consecutiveWins = 0;
  let consecutiveLosses = 0;

  for (const game of games) {
    const isWin = game.cashOutPosition !== null && game.cashOutPosition >= 3;
    const isLoss = game.hitBone || (game.cashOutPosition !== null && game.cashOutPosition < 3);

    if (isWin) {
      consecutiveLosses = 0;
      consecutiveWins++;
    } else if (isLoss) {
      consecutiveWins = 0;
      consecutiveLosses++;
    }
  }

  // Calculate last 5 and 10 games
  const last5Games = games.slice(0, 5).reduce(
    (acc: any, game: any) => {
      const isWin = game.cashOutPosition !== null && game.cashOutPosition >= 3;
      if (isWin) acc.wins++;
      else acc.losses++;
      return acc;
    },
    { wins: 0, losses: 0 }
  );

  const last10Games = games.slice(0, 10).reduce(
    (acc: any, game: any) => {
      const isWin = game.cashOutPosition !== null && game.cashOutPosition >= 3;
      if (isWin) acc.wins++;
      else acc.losses++;
      return acc;
    },
    { wins: 0, losses: 0 }
  );

  return {
    consecutiveWins,
    consecutiveLosses,
    last5Games,
    last10Games,
  };
}
